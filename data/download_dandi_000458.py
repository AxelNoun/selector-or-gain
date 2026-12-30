"""Read from DANDI 000458 what test 6 needs, without downloading the files.

Consumes: version 0.230317.0039 of the dandiset of Claar et al. (2023),
          doi:10.48324/dandi.000458/0.230317.0039 (CC-BY-4.0 in the metadata of
          that version, read on 2026-12-29; 24 files, 361.5 GB in all). Each
          file is opened over HTTP and only the blocks that hold the table of
          trials, the table of electrodes and the EEG around each electrical
          pulse are fetched.
Produces: data/derived/dandi_000458/<session>.npz, one per file: for each
          condition (state, current, depth, target, running or not) the sum
          over valid trials of the EEG from -2 to 2 s around the pulse, in
          volts, and the number of trials, a trial being left out when the
          data set flags it invalid or when its 4 s run off the recording or
          across a pause; and manifest.tsv with the bytes
          fetched from each file and the SHA-256 of what was written.
          Nothing is tracked.
Assumption: an asset identifier of a published version names fixed content.
            The files are not fetched whole, so their published SHA-256 is not
            checked; the size of each asset is. A pulse is placed at the first
            EEG sample at or after the start time of its trial.

Usage: python data/download_dandi_000458.py [--jobs N]
"""

import argparse
import hashlib
import io
import urllib.request
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import h5py
import numpy as np

from selector_or_gain.analysis.claar import SPAN

API = "https://api.dandiarchive.org/api/assets"
DERIVED = Path(__file__).resolve().parent / "derived" / "dandi_000458"
BLOCK = 1 << 22
CACHED_BLOCKS = 48
CHUNK_CACHE = 1 << 28
STRETCH = 100_000
EEG = "acquisition/ElectricalSeriesEEG"
STATES = ("awake", "isoflurane")
#: Session, asset identifier, bytes.
ASSETS = (
    ("sub-521885_ses-20200709", "6ab37be4-adfe-4bea-a031-eb1a2b0782a8", 312_139_546),
    ("sub-521886_ses-20200716", "d77558e6-1b16-49c2-9f61-885d63701331", 504_307_581),
    ("sub-521887_ses-20200730", "ec27a42e-098f-418e-b5e6-1424d5bbdb90", 428_192_135),
    ("sub-543393_ses-20200820", "73689194-02e4-40c5-9936-5c6ed7cfb99d", 527_509_576),
    ("sub-543394_ses-20200827", "f00ff515-1833-4f4f-bd9e-9c7dbf353397", 589_190_292),
    ("sub-546655_ses-20201023", "8e6e4eec-c987-4dea-bf45-c59052bdbee0", 14_872_627_051),
    ("sub-551397_ses-20210211", "d966b247-2bac-4ef0-8b80-aae010f50c98", 15_202_442_994),
    ("sub-551399_ses-20210128", "942c7978-09e1-41f6-a2eb-00f0a70ddfde", 11_687_836_529),
    ("sub-569062_ses-20210218", "b50c782a-1c0c-4d26-8b7e-da6c3fabc090", 24_829_252_031),
    ("sub-569064_ses-20210408", "938f9620-10a4-4b72-9fbf-487e273ebcb6", 25_890_182_136),
    ("sub-569068_ses-20210304", "d983e868-92e8-48a3-b23f-4254fafa1502", 27_288_590_471),
    ("sub-569069_ses-20210312", "36dc1ee7-9157-4826-b389-14e5a888dece", 22_471_663_122),
    ("sub-569070_ses-20210401", "7b2e1a9c-0900-4f5d-9be7-a2dcb2ca5cb3", 1_124_308_400),
    ("sub-569072_ses-20210422", "1178a345-d6a7-467a-a193-37a6a86df21f", 13_304_265_059),
    ("sub-569073_ses-20210415", "4db6170e-185a-4ed9-bb5e-c1f69a3c6cff", 26_729_211_995),
    ("sub-569073_ses-20210416", "488238b2-11f9-4c50-a3ec-414d1f3e91ab", 13_200_523_477),
    ("sub-571619_ses-20210319", "3589f22f-c30c-427b-9e48-d1c27d4a9c65", 23_171_959_305),
    ("sub-571620_ses-20210513", "cd2d17f3-9846-4b51-b7c9-366ea422ef9e", 23_246_547_092),
    ("sub-575102_ses-20210603", "9e3c6ff0-de3c-4d7c-86bb-e5b8c980821d", 24_332_634_364),
    ("sub-586466_ses-20210729", "52d02063-b696-4f17-b342-6f54c57b80db", 14_282_619_785),
    ("sub-586468_ses-20210819", "db2372af-f041-42c8-a5f1-594be5a83c9e", 22_105_059_491),
    ("sub-590479_ses-20210921", "8acbe845-c9ce-411c-81ba-77b33de17a2e", 12_027_340_272),
    ("sub-590480_ses-20211111", "6ecc433b-e0dc-4756-828d-4d775f228ffc", 21_088_736_780),
    ("sub-599017_ses-20220210", "42114d91-f4af-415f-84a8-8e4a01ce2501", 22_265_170_072),
)


class Remote(io.RawIOBase):
    """A file read over HTTP by ranges, in blocks kept in a small cache."""

    def __init__(self, url: str, size: int) -> None:
        request = urllib.request.Request(url, headers={"Range": "bytes=0-0"})
        with urllib.request.urlopen(request) as answer:
            self.url = answer.url
            total = int(answer.headers["Content-Range"].rsplit("/", 1)[1])
        if total != size:
            raise OSError(f"{url} has {total} bytes, expected {size}")
        self.size = size
        self.position = 0
        self.fetched = 0
        self.blocks: OrderedDict[int, bytes] = OrderedDict()

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.position

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        origin = {io.SEEK_SET: 0, io.SEEK_CUR: self.position, io.SEEK_END: self.size}
        self.position = origin[whence] + offset
        return self.position

    def block(self, index: int) -> bytes:
        if index in self.blocks:
            self.blocks.move_to_end(index)
            return self.blocks[index]
        first = index * BLOCK
        last = min(first + BLOCK, self.size) - 1
        request = urllib.request.Request(
            self.url, headers={"Range": f"bytes={first}-{last}"}
        )
        for attempt in range(5):
            try:
                with urllib.request.urlopen(request, timeout=120) as answer:
                    content = answer.read()
                break
            except OSError:
                if attempt == 4:
                    raise
        if len(content) != last - first + 1:
            raise OSError(f"short read of block {index} of {self.url}")
        self.fetched += len(content)
        self.blocks[index] = content
        if len(self.blocks) > CACHED_BLOCKS:
            self.blocks.popitem(last=False)
        return content

    def readinto(self, buffer) -> int:
        wanted = min(len(buffer), self.size - self.position)
        done = 0
        while done < wanted:
            index, inside = divmod(self.position, BLOCK)
            piece = self.block(index)[inside : inside + wanted - done]
            buffer[done : done + len(piece)] = piece
            done += len(piece)
            self.position += len(piece)
        return done


def text(values) -> np.ndarray:
    return np.array([v.decode() if isinstance(v, bytes) else str(v) for v in values])


def first_sample_at(timestamps: h5py.Dataset, moment: float, step: float) -> int:
    """Index of the first sample at or after `moment`.

    The index is first guessed from the mean sampling step and then searched
    in a short stretch around the guess; the whole vector is bisected only if
    the stretch does not bracket the moment.
    """
    count = timestamps.shape[0]
    guess = int(round((moment - timestamps[0]) / step))
    low, high = max(guess - 500, 0), min(guess + 500, count)
    if low < high:
        stretch = timestamps[low:high]
        if stretch[0] < moment <= stretch[-1]:
            return low + int(np.searchsorted(stretch, moment, side="left"))
    low, high = 0, count
    while low < high:
        middle = (low + high) // 2
        if timestamps[middle] < moment:
            low = middle + 1
        else:
            high = middle
    return low


def reduce(stream, output: Path) -> None:
    """Sums of the EEG around the pulses of one session, per condition."""
    with h5py.File(stream, "r", rdcc_nbytes=CHUNK_CACHE) as nwb:
        trials = nwb["intervals/trials"]
        columns = {
            name: text(trials[name][()])
            for name in (
                "behavioral_epoch",
                "stimulus_type",
                "estim_current",
                "estim_target_depth",
                "estim_target_region",
            )
        }
        start = trials["start_time"][()]
        running = trials["is_running"][()].astype(bool)
        wanted = (columns["stimulus_type"] == "electrical") & np.isin(
            columns["behavioral_epoch"], STATES
        )
        usable = wanted & trials["is_valid"][()].astype(bool)
        # The table of electrodes also lists the Neuropixels channels; the EEG
        # series points to its own rows.
        electrodes = nwb["general/extracellular_ephys/electrodes"]
        rows = nwb[f"{EEG}/electrodes"][()]
        data = nwb[f"{EEG}/data"]
        timestamps = nwb[f"{EEG}/timestamps"]
        count = timestamps.shape[0]
        # A recording can hold a pause, so the step is the median over a
        # stretch and not the span divided by the number of samples.
        step = float(np.median(np.diff(timestamps[:STRETCH])))
        half = int(round(SPAN / step))
        keys = np.array(
            [
                "|".join(
                    [
                        columns["behavioral_epoch"][k],
                        columns["estim_current"][k],
                        columns["estim_target_depth"][k],
                        columns["estim_target_region"][k],
                        "running" if running[k] else "still",
                    ]
                )
                for k in range(start.size)
            ]
        )
        conditions = sorted(set(keys[usable]))
        sums = np.zeros((len(conditions), 2 * half, data.shape[1]))
        trials_summed = np.zeros(len(conditions), dtype=int)
        off_record = 0
        for k in np.flatnonzero(usable):
            centre = first_sample_at(timestamps, start[k], step)
            if centre - half < 0 or centre + half > count:
                off_record += 1
                continue
            lasted = timestamps[centre + half - 1] - timestamps[centre - half]
            if abs(lasted - (2 * half - 1) * step) > step:
                off_record += 1
                continue
            where = conditions.index(keys[k])
            sums[where] += data[centre - half : centre + half]
            trials_summed[where] += 1
        np.savez_compressed(
            output,
            conditions=np.array(conditions),
            sums=sums * data.attrs["conversion"],
            trials=trials_summed,
            rate=1.0 / step,
            valid=electrodes["is_data_valid"][()].astype(bool)[rows],
            location=text(electrodes["location"][()])[rows],
            stimulus=str(nwb["general/stimulus"][()].decode()),
            invalid=int((wanted & ~usable).sum()),
            off_record=off_record,
        )


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def session(entry: tuple[str, str, int]) -> str:
    name, asset, size = entry
    output = DERIVED / f"{name}.npz"
    line = DERIVED / f"{name}.read.tsv"
    if not (output.exists() and line.exists()):
        remote = Remote(f"{API}/{asset}/download/", size)
        reduce(remote, output)
        line.write_text(f"{name}\t{asset}\t{size}\t{remote.fetched}\t{sha256(output)}")
    print(name, "done", flush=True)
    return line.read_text()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=4)
    arguments = parser.parse_args()
    DERIVED.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(arguments.jobs) as pool:
        lines = list(pool.map(session, ASSETS))
    header = "session\tasset\tbytes\tbytes_fetched\tsha256_of_npz\n"
    (DERIVED / "manifest.tsv").write_text(header + "\n".join(lines) + "\n")
    fetched = sum(int(line.split("\t")[3]) for line in lines)
    print(f"{len(lines)} sessions, {fetched / 1e9:.2f} GB fetched")


if __name__ == "__main__":
    main()
