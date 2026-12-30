"""Download the pupil diameter of the IBL sessions of test 1 and reduce it.

Consumes: data/raw/ibl and data/derived/ibl (see data/download_ibl.py), and from
          the same public bucket (CC-BY 4.0), for each session reduced there,
          the pupil diameter of the left camera and the times of its frames.
Produces: data/raw/ibl/sessions/<session>/video/ with the two files, checked
          against the size and MD5 of the cache and kept; one file
          data/derived/ibl_pupil/<session>.npz with, for every trial of the
          session, the mean diameter over the 200 ms before stimulus onset and
          the number of frames it rests on; and manifest.tsv listing every file
          read. Nothing is tracked.
Assumption: the file of features read is the one the cache marks as the default
            revision; the smoothed diameter is used as published, frames whose
            diameter is missing are left out of the mean, and a trial without a
            valid frame in the window gets no value. A session without both
            files is listed and gets no file.

Usage: python data/download_ibl_pupil.py [--jobs N]
"""

import argparse
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from selector_or_gain.analysis import ibl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from download_ibl import RAW, digest, fetch  # noqa: E402

DERIVED = RAW.parents[1] / "derived" / "ibl_pupil"
COUNTS = RAW.parents[1] / "derived" / "ibl"
CAMERA = "_ibl_leftCamera"
NAMES = (f"{CAMERA}.times.npy", f"{CAMERA}.features.pqt")
COLUMN = "pupilDiameter_smooth"


def camera_files(datasets: list[dict]) -> dict[str, dict[str, tuple]]:
    """Per session, the path, identifier, size and MD5 of the two files."""
    files: dict[str, dict[str, tuple]] = {}
    for row in datasets:
        name = row["rel_path"].rsplit("/", 1)[-1]
        if name in NAMES and row["default_revision"]:
            entry = (row["rel_path"], row["id"], row["file_size"], row["hash"])
            files.setdefault(row["eid"], {})[name] = entry
    return files


def checked(session_path: str, eid: str, name: str, entry: tuple) -> Path:
    rel_path, identifier, size, md5 = entry
    stem, extension = rel_path.rsplit(".", 1)
    key = f"data/{session_path}/{stem}.{identifier}.{extension}"
    target = RAW / "sessions" / eid / "video" / name
    if not target.exists():
        fetch(urllib.parse.quote(key), target)
    if target.stat().st_size != size or digest(target, "md5") != md5:
        target.unlink()
        raise OSError(f"{key} does not match the size or MD5 of the cache")
    return target


def reduce_session(tables: ibl.Tables, eid: str, files: dict[str, tuple]) -> list:
    path = tables.session_path[eid]
    times_file, features_file = (checked(path, eid, n, files[n]) for n in NAMES)
    times = np.load(times_file)
    diameter = pq.read_table(features_file, columns=[COLUMN])[COLUMN].to_numpy()
    if times.shape != diameter.shape:
        raise ValueError(f"{eid}: {times.size} frame times, {diameter.size} diameters")
    onsets = tables.session_trials(eid)["stimOn_times"]
    pupil, frames = ibl.pupil_before(times, diameter, onsets)
    np.savez_compressed(DERIVED / f"{eid}.npz", pupil=pupil, frames=frames)
    return [
        f"{path}/{files[n][0]}\t{files[n][1]}\t{files[n][2]}\t{files[n][3]}"
        for n in NAMES
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=4)
    arguments = parser.parse_args()
    tables = ibl.load_tables(RAW)
    files = camera_files(pq.read_table(RAW / "cache" / "datasets.pqt").to_pylist())
    sessions = sorted(p.stem for p in COUNTS.glob("*.npz"))
    DERIVED.mkdir(parents=True, exist_ok=True)
    complete = [e for e in sessions if len(files.get(e, {})) == len(NAMES)]
    for eid in sorted(set(sessions) - set(complete)):
        print(f"no pupil diameter: {eid} ({tables.subject[eid]})")
    with ThreadPoolExecutor(arguments.jobs) as pool:
        results = pool.map(lambda e: reduce_session(tables, e, files[e]), complete)
        lines = [line for session in results for line in session]
    manifest = DERIVED / "manifest.tsv"
    manifest.write_text("file\tdataset\tbytes\tmd5\n" + "\n".join(sorted(lines)) + "\n")
    total = sum(int(line.split("\t")[2]) for line in lines)
    print(f"{len(complete)} of {len(sessions)} sessions, {total / 1e9:.2f} GB read")
    print(f"manifest SHA-256 {digest(manifest, 'sha256')}")


if __name__ == "__main__":
    main()
