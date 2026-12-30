"""Check how the units of the IBL table are numbered in the spike files.

Consumes: the tables fetched by data/download_ibl.py and, from the same public
          bucket, for every probe of the table of units: the file of unit
          identifiers and the table of unit metrics of the sorting (0.2 GB in
          all). With --spikes, also the spike clusters of the probes test 1
          reads on which the two numberings differ (84 MB per probe on
          average), deleted once counted.
Produces: counts on standard output. Nothing is written but the files fetched,
          under data/raw/ibl/sessions/.
Assumption: a unit is the same in the table and in a file when its identifier
            is the same. The number of a unit in the spike file is then its
            row in the file of identifiers; the check is that this row, and
            not the column cluster_id of the table, gives back the spike count
            the table publishes for the unit.

Usage: python data/check_ibl_cluster_numbers.py [--spikes] [--jobs N]
"""

import argparse
from concurrent.futures import ThreadPoolExecutor

import download_ibl
import numpy as np
import pyarrow.parquet as pq

from selector_or_gain.analysis import ibl

METRICS_FILE = "clusters.metrics.pqt"
CLUSTERS_FILE = "spikes.clusters.npy"
NAMES = (download_ibl.UUID_FILE, METRICS_FILE, CLUSTERS_FILE)


def sortings(datasets: list[dict]) -> dict[str, dict[tuple[str, str], dict]]:
    """Per session, the files of each probe and sorting."""
    found: dict[str, dict[tuple[str, str], dict]] = {}
    for row in datasets:
        parts = row["rel_path"].split("/")
        if parts[0] != "alf" or download_ibl.SORTING not in parts[2:3]:
            continue
        if parts[-1] in NAMES and len(parts) in (4, 5):
            sorting = parts[3] if len(parts) == 5 else ""
            files = found.setdefault(row["eid"], {}).setdefault((parts[1], sorting), {})
            files[parts[-1]] = (row["id"], row["file_size"], row["hash"])
    return found


def compare(eid: str, probes: dict, units: dict, spikes: set) -> list[dict]:
    """One record per probe of the session that the table describes."""
    records, seen = [], set()
    for (probe, sorting), files in sorted(probes.items()):
        if probe in seen or download_ibl.UUID_FILE not in files:
            continue
        paths = {
            name: download_ibl.checked(eid, probe, sorting, name, files[name])
            for name in (download_ibl.UUID_FILE, METRICS_FILE)
            if name in files
        }
        listed = paths[download_ibl.UUID_FILE].read_text().split()[1:]
        rows = np.array([k for k, u in enumerate(listed) if u in units])
        if rows.size == 0:
            continue
        seen.add(probe)
        numbers, counts = np.array([units[listed[k]] for k in rows]).T
        record = {
            "units": rows.size,
            "listed": len(listed),
            "same": bool(np.array_equal(rows, numbers)),
            "ordered": bool(np.all(np.diff(numbers) > 0)),
        }
        if METRICS_FILE in paths:
            metrics = pq.read_table(
                paths[METRICS_FILE], columns=["cluster_id", "spike_count"]
            )
            record["metrics_rows"] = metrics.num_rows == len(listed)
            if record["metrics_rows"]:
                record["metrics_number"] = bool(
                    np.array_equal(np.array(metrics["cluster_id"])[rows], numbers)
                )
                record["metrics_count"] = bool(
                    np.array_equal(np.array(metrics["spike_count"])[rows], counts)
                )
        if not record["same"] and f"{eid} {probe}" in spikes:
            path = download_ibl.checked(
                eid, probe, sorting, CLUSTERS_FILE, files[CLUSTERS_FILE]
            )
            sorted_spikes = np.bincount(np.load(path), minlength=len(listed))
            path.unlink()
            by_number = np.zeros(rows.size)
            inside = numbers < sorted_spikes.size
            by_number[inside] = sorted_spikes[numbers[inside].astype(int)]
            record["by_row"] = int(np.sum(sorted_spikes[rows] == counts))
            record["by_number"] = int(np.sum(by_number == counts))
        records.append(record)
    return records


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spikes", action="store_true", help="count the spike files")
    parser.add_argument("--jobs", type=int, default=8)
    arguments = parser.parse_args()
    download_ibl.fetch_tables()
    raw = download_ibl.RAW
    download_ibl.PATHS.update(ibl.load_tables(raw).session_path)
    table = pq.read_table(
        raw / "aggregates" / "clusters.pqt",
        columns=["uuids", "cluster_id", "spike_count", "eid", "pid"],
    ).to_pydict()
    units: dict[str, dict] = {}
    for uuid, number, count, eid in zip(
        table["uuids"],
        table["cluster_id"],
        table["spike_count"],
        table["eid"],
        strict=True,
    ):
        units.setdefault(eid, {})[uuid] = (number, count)
    spikes = set()
    manifest = download_ibl.DERIVED / "manifest.tsv"
    if arguments.spikes:
        session = {path: eid for eid, path in download_ibl.PATHS.items()}
        for line in manifest.read_text().splitlines()[1:]:
            parts = line.split("\t")[0].split("/")
            spikes.add(f"{session['/'.join(parts[:5])]} {parts[5]}")
    probes = sortings(pq.read_table(raw / "cache" / "datasets.pqt").to_pylist())
    with ThreadPoolExecutor(arguments.jobs) as pool:
        results = pool.map(
            lambda eid: compare(eid, probes.get(eid, {}), units[eid], spikes),
            sorted(units),
        )
        records = [record for session in results for record in session]

    differing = [r for r in records if not r["same"]]
    print(f"probes of the table: {len(set(table['pid']))}")
    print(f"probes found in the files: {len(records)}")
    print(f"units of the table: {len(table['uuids'])}")
    print(f"units found in the files: {sum(r['units'] for r in records)}")
    other = sum(r["units"] != r["listed"] for r in records)
    print(f"probes whose file lists units the table does not have: {other}")
    same = len(records) - len(differing)
    print(f"probes where cluster_id is the row of the unit: {same}")
    print(f"probes where it is not: {len(differing)}")
    rising = sum(r["ordered"] for r in differing)
    print(f"  of which cluster_id still rises with the row: {rising}")
    for label, group in (
        ("all probes", records),
        ("probes where it is not", differing),
    ):
        absent = sum("metrics_rows" not in r for r in group)
        print(f"{label}: no metrics table in the sorting: {absent}")
        compared = [r for r in group if r.get("metrics_rows")]
        print(f"{label}: metrics table with one row per listed unit: {len(compared)}")
        print(
            "  its cluster_id is that of the table: "
            f"{sum(r['metrics_number'] for r in compared)}"
        )
        print(
            "  its spike counts, taken by row, are those of the table: "
            f"{sum(r['metrics_count'] for r in compared)}"
        )
    if arguments.spikes:
        counted = [r for r in differing if "by_row" in r]
        print(f"spike files counted: {len(counted)} probes that test 1 reads")
        print(f"  units of the table on them: {sum(r['units'] for r in counted)}")
        by_row = sum(r["by_row"] for r in counted)
        print(f"  published spike count recovered by the row: {by_row}")
        by_number = sum(r["by_number"] for r in counted)
        print(f"  published spike count recovered by cluster_id: {by_number}")


if __name__ == "__main__":
    main()
