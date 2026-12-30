"""Download what test 1 needs from the IBL Brain-Wide Map and reduce it.

Consumes: the public bucket of the release, read without an account
          (https://registry.opendata.aws/ibl-brain-wide-map, CC-BY 4.0 on that
          page, read on 2026-12-29): the tables of units and trials of the
          2023_Q4_IBL_et_al_BWM_2 aggregate, the cache of the Brainwidemap tag,
          and, for each probe the frozen rules keep, the spike times and spike
          clusters of the sorting those tables describe.
Produces: data/raw/ibl/aggregates/{clusters,trials}.pqt and data/raw/ibl/cache/
          (81.1 MB downloaded), then one file data/derived/ibl/<session>.npz with
          the spike counts of the good units of the kept regions, 0 to 125 ms
          after stimulus onset, for every trial of the session, and
          data/derived/ibl/manifest.tsv listing every file read with its size
          and MD5. Nothing is tracked.
Assumption: the three tables are the ones whose SHA-256 is below; each spike
            file must match the MD5 the cache gives for it. The spike files of
            a probe (145 MB on average) are deleted once its counts are
            written, unless --keep is given: the 134 probes read weigh 19.4 GB,
            more than the disk this was written on could spare.

Usage: python data/download_ibl.py [--keep] [--jobs N]
"""

import argparse
import hashlib
import sys
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from selector_or_gain.analysis import ibl

BUCKET = "https://ibl-brain-wide-map-public.s3.amazonaws.com"
TABLES = {
    "aggregates/clusters.pqt": (
        "aggregates/2023_Q4_IBL_et_al_BWM_2/clusters.pqt",
        52_099_996,
        "8528f54be74e96da93b416cdadf84e3f27e77ec005730708c8d5d7eb6c2ba588",
    ),
    "aggregates/trials.pqt": (
        "aggregates/2023_Q4_IBL_et_al_BWM_2/trials.pqt",
        24_212_510,
        "fc2046db616d30a0388f1ad35fdef696781b230cb3e8f17416433241418802ae",
    ),
    "cache/cache.zip": (
        "caches/openalyx/Brainwidemap/cache.zip",
        4_749_919,
        "0af393432784fedeb9ea4191c8ffe373a8bfeed4f1ea3efe7b53156ba4b5e0d0",
    ),
}
HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "ibl"
DERIVED = HERE / "derived" / "ibl"
SORTING = "pykilosort"
SPIKE_FILES = ("spikes.times.npy", "spikes.clusters.npy")
UUID_FILE = "clusters.uuids.csv"
CHUNK = 1 << 22


def digest(path: Path, algorithm: str) -> str:
    state = hashlib.new(algorithm)
    with path.open("rb") as stream:
        while block := stream.read(CHUNK):
            state.update(block)
    return state.hexdigest()


def fetch(key: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    with urllib.request.urlopen(f"{BUCKET}/{key}") as source, partial.open("wb") as f:
        while block := source.read(CHUNK):
            f.write(block)
    partial.replace(target)


def fetch_tables() -> None:
    for name, (key, size, sha256) in TABLES.items():
        target = RAW / name
        if not target.exists():
            fetch(key, target)
        if target.stat().st_size != size or digest(target, "sha256") != sha256:
            sys.exit(f"{target} is not the file this script was written for")
    with zipfile.ZipFile(RAW / "cache" / "cache.zip") as bundle:
        bundle.extractall(RAW / "cache")


def wanted_units(tables: ibl.Tables) -> dict[str, np.ndarray]:
    """Rows of the units to count, per session.

    Every region of the frozen file in the sessions its rules keep, and the
    control region in the sessions of the animals that have the tested region.
    """
    rows: dict[str, list[np.ndarray]] = {}
    for region in (ibl.TEGMENTUM, *ibl.REPORTED):
        for eid, mine in ibl.region_sessions(tables, region).items():
            rows.setdefault(eid, []).append(mine)
    animals = {
        tables.subject[eid] for eid in ibl.region_sessions(tables, ibl.TEGMENTUM)
    }
    for eid, mine in ibl.region_sessions(tables, ibl.CONTROL).items():
        if tables.subject[eid] in animals:
            rows.setdefault(eid, []).append(mine)
    return {eid: np.concatenate(parts) for eid, parts in rows.items()}


def probe_files(datasets: list[dict]) -> dict[str, dict[str, dict[str, dict]]]:
    """Per session, probe and sorting, the identifier, size and MD5 of each file.

    A probe can hold several sortings: the first one, and revisions in folders
    named with a date between hashes. The sorting is "" for the first one.
    """
    probes: dict[str, dict[str, dict[str, dict]]] = {}
    for row in datasets:
        parts = row["rel_path"].split("/")
        if parts[0] != "alf" or SORTING not in parts[2:3]:
            continue
        if parts[-1] in (*SPIKE_FILES, UUID_FILE) and len(parts) in (4, 5):
            sorting = parts[3] if len(parts) == 5 else ""
            session = probes.setdefault(row["eid"], {})
            files = session.setdefault(parts[1], {}).setdefault(sorting, {})
            files[parts[-1]] = (row["id"], row["file_size"], row["hash"])
    return probes


def checked(eid: str, probe: str, sorting: str, name: str, entry: tuple) -> Path:
    identifier, size, md5 = entry
    stem, extension = name.rsplit(".", 1)
    folder = "/".join(part for part in ("alf", probe, SORTING, sorting) if part)
    key = f"data/{PATHS[eid]}/{folder}/{stem}.{identifier}.{extension}"
    target = RAW / "sessions" / eid / probe / sorting.strip("#") / name
    if not target.exists():
        fetch(urllib.parse.quote(key), target)
    if target.stat().st_size != size or digest(target, "md5") != md5:
        target.unlink()
        raise OSError(f"{key} does not match the size or MD5 of the cache")
    return target


def sorting_of_table(tables: ibl.Tables, eid: str, probe: str, rows: np.ndarray):
    """The sorting of a probe that the table of units describes, if any holds
    wanted units: its name, the rows of those units and their numbers.

    The row of a unit in the file of identifiers is its number in the spike
    file. The column cluster_id of the table is not used: on 79 of the 699
    probes it is the numbering of the table of metrics of the sorting, which
    skips values (data/check_ibl_cluster_numbers.py).
    """
    for sorting, files in sorted(FILES[eid][probe].items()):
        listed = checked(eid, probe, sorting, UUID_FILE, files[UUID_FILE])
        position = {u: k for k, u in enumerate(listed.read_text().split()[1:])}
        mine = rows[np.isin(tables.unit_uuid[rows], list(position))]
        if mine.size:
            clusters = np.array([position[u] for u in tables.unit_uuid[mine]])
            return sorting, mine, clusters, len(position)
    return None


def reduce_session(tables: ibl.Tables, eid: str, rows: np.ndarray, keep: bool) -> list:
    """Counts of the wanted units of one session, and the files read for them."""
    output = DERIVED / f"{eid}.npz"
    lines_file = DERIVED / f"{eid}.files.tsv"
    if output.exists() and lines_file.exists():
        return lines_file.read_text().splitlines()
    onsets = tables.session_trials(eid)["stimOn_times"]
    uuids, regions, counts, lines = [], [], [], []
    for probe in sorted(FILES[eid]):
        described = sorting_of_table(tables, eid, probe, rows)
        if described is None:
            continue
        sorting, mine, clusters, listed = described
        files = FILES[eid][probe][sorting]
        paths = [checked(eid, probe, sorting, n, files[n]) for n in SPIKE_FILES]
        times, spike_clusters = (np.load(p) for p in paths)
        sorted_spikes = np.bincount(spike_clusters, minlength=listed)
        if not np.array_equal(sorted_spikes[clusters], tables.unit_spikes[mine]):
            raise ValueError(f"{eid} {probe}: spike counts differ from the table")
        counts.append(ibl.window_counts(times, spike_clusters, clusters, onsets))
        uuids.append(tables.unit_uuid[mine])
        regions.append(tables.unit_region[mine])
        for name in (UUID_FILE, *SPIKE_FILES):
            identifier, size, md5 = files[name]
            where = "/".join(x for x in (PATHS[eid], probe, sorting, name) if x)
            lines.append(f"{where}\t{identifier}\t{size}\t{md5}")
        del times, spike_clusters
        if not keep:
            for p in paths:
                p.unlink()
    found = np.concatenate(uuids) if uuids else np.array([])
    if found.size != rows.size:
        raise ValueError(f"{eid}: {rows.size - found.size} units not found on a probe")
    np.savez_compressed(
        output,
        uuids=found,
        regions=np.concatenate(regions),
        counts=np.concatenate(counts, axis=1),
    )
    lines_file.write_text("\n".join(lines) + "\n")
    return lines


PATHS: dict[str, str] = {}
FILES: dict[str, dict[str, dict[str, dict]]] = {}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--keep", action="store_true", help="keep the spike files")
    parser.add_argument("--jobs", type=int, default=4)
    arguments = parser.parse_args()
    fetch_tables()
    tables = ibl.load_tables(RAW)
    PATHS.update(tables.session_path)
    FILES.update(probe_files(pq.read_table(RAW / "cache" / "datasets.pqt").to_pylist()))
    wanted = wanted_units(tables)
    DERIVED.mkdir(parents=True, exist_ok=True)
    print(f"{len(wanted)} sessions to reduce", flush=True)
    with ThreadPoolExecutor(arguments.jobs) as pool:
        results = pool.map(
            lambda item: reduce_session(tables, *item, arguments.keep), wanted.items()
        )
        lines = [line for session in results for line in session]
    manifest = DERIVED / "manifest.tsv"
    manifest.write_text("file\tdataset\tbytes\tmd5\n" + "\n".join(sorted(lines)) + "\n")
    total = sum(int(line.split("\t")[2]) for line in lines)
    probes = len({line.rsplit("/", 1)[0] for line in lines})
    print(f"{len(lines)} files, {probes} probes, {total / 1e9:.2f} GB read")
    print(f"manifest SHA-256 {digest(manifest, 'sha256')}")


if __name__ == "__main__":
    main()
