"""Test 1 on the IBL Brain-Wide Map: replication on detected trials.

Consumes: data/raw/ibl and data/derived/ibl (see data/download_ibl.py)
Produces: results/test1_ibl_scores.tsv, one row per region and session, and on
          standard output the same rows, the Student interval of each region on
          animal means, and what `presence_verdict` returns for the midbrain
          reticular nucleus against primary visual cortex. Each row is also
          written to standard error as it is computed.
Assumption: the rules frozen in predictions/test-1-brainstem-specificity.md
            for the replication: side of the stimulus on detected trials, 0 to
            125 ms, first movement at 125 ms or later, null of 200
            pseudo-sessions. Not confirmatory: the published article already
            reports this signal, and on these trials the side of the stimulus
            is also the side of the coming turn. The choices the frozen file
            leaves open are in decision 36 of docs/decisions.md.

A row already in the file of scores is not computed again, so that a run of
several hours can be resumed; delete the file to recompute everything.

Usage: python scripts/test1_ibl.py [jobs]
"""

import sys
from pathlib import Path

import numpy as np

from selector_or_gain.analysis import ibl
from selector_or_gain.analysis.decoding import (
    OUTER_FOLDS,
    PERMUTATIONS,
    SEED,
    corrected_score_against,
)
from selector_or_gain.analysis.verdict import direction_verdict, presence_verdict

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "ibl"
DERIVED = ROOT / "data" / "derived" / "ibl"
SCORES = ROOT / "results" / "test1_ibl_scores.tsv"
SHARES = (0.25, 0.5, 0.75)
HEADER = "region\tsession\tanimal\tunits\tleft\tright\tredrawn\tscore\traw\tnull"


def sessions_of(tables: ibl.Tables, region: str) -> list[str]:
    """Sessions the frozen rules keep for a region, in a fixed order.

    The control is only read in the animals that have the tested region.
    """
    tested = {tables.subject[e] for e in ibl.region_sessions(tables, ibl.TEGMENTUM)}
    kept = []
    for eid in sorted(ibl.region_sessions(tables, region)):
        trials = tables.session_trials(eid)
        if trials["choice"].size < ibl.MIN_TRIALS or not ibl.enough_detected(trials):
            continue
        if region == ibl.CONTROL and tables.subject[eid] not in tested:
            continue
        kept.append(eid)
    return kept


def score(tables: ibl.Tables, region: str, eid: str, order: int, jobs: int) -> str:
    trials = tables.session_trials(eid)
    kept = ibl.detected(trials)
    side = ibl.right_side(trials)[kept]
    stored = np.load(DERIVED / f"{eid}.npz")
    counts = stored["counts"][:, stored["regions"] == region][kept].astype(float)
    # One stream per session, whatever the region: the regions of a session
    # are scored against the same pseudo-sessions.
    rng = np.random.default_rng([SEED, order])
    null, redrawn = ibl.null_sides(kept.size, kept, PERMUTATIONS, rng, OUTER_FOLDS)
    numbers = corrected_score_against(counts, side, null, n_jobs=jobs)
    per_side = np.bincount(side, minlength=2)
    return "\t".join(
        [region, eid, tables.subject[eid], str(counts.shape[1])]
        + [str(per_side[0]), str(per_side[1]), str(redrawn)]
        + [f"{v:.4f}" for v in numbers]
    )


def interval(rows: list[list[str]]) -> str:
    scores = np.array([float(r[7]) for r in rows])
    animals = np.array([r[2] for r in rows])
    label = f"{len(rows)} sessions, {np.unique(animals).size} animals"
    try:
        low, high = direction_verdict(scores, animals).intervals["difference"]
    except ValueError:
        return f"{label}, no interval below three animals"
    return f"{label}, mean score per animal in [{low:.3f}, {high:.3f}]"


def main() -> None:
    jobs = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    tables = ibl.load_tables(RAW)
    order = {eid: k for k, eid in enumerate(sorted(tables.subject))}
    SCORES.parent.mkdir(exist_ok=True)
    if not SCORES.exists():
        SCORES.write_text(HEADER + "\n")
    done = {tuple(line.split("\t")[:2]) for line in SCORES.read_text().splitlines()}
    for region in (ibl.TEGMENTUM, ibl.CONTROL, *ibl.REPORTED):
        for eid in sessions_of(tables, region):
            if (region, eid) in done:
                continue
            row = score(tables, region, eid, order[eid], jobs)
            with SCORES.open("a") as stream:
                stream.write(row + "\n")
            print(row, file=sys.stderr, flush=True)

    rows = [line.split("\t") for line in SCORES.read_text().splitlines()[1:]]
    by_region = {
        region: [r for r in rows if r[0] == region]
        for region in (ibl.TEGMENTUM, ibl.CONTROL, *ibl.REPORTED)
    }
    print(SCORES.read_text().replace("\t", " | "))
    print("== intervals at 98.75% on animal means, no verdict ==")
    for region, mine in by_region.items():
        raw = np.mean([float(r[8]) for r in mine])
        null = np.mean([float(r[9]) for r in mine])
        redrawn = sum(int(r[6]) for r in mine)
        print(
            f"{region}: {interval(mine)}; mean balanced accuracy {raw:.3f}, "
            f"mean of the null {null:.3f}, pseudo-sessions drawn again {redrawn}"
        )

    print("\n== rule of test 1 on the replication, not a verdict of record ==")
    pair = by_region[ibl.TEGMENTUM] + by_region[ibl.CONTROL]
    tegmentum = np.array(
        [float(r[7]) if r[0] == ibl.TEGMENTUM else np.nan for r in pair]
    )
    control = np.array([float(r[7]) if r[0] == ibl.CONTROL else np.nan for r in pair])
    animals = np.array([r[2] for r in pair])
    for share in SHARES:
        v = presence_verdict(tegmentum, control, animals, share=share)
        intervals = "; ".join(
            f"{k} [{a:.3f}, {b:.3f}]" for k, (a, b) in v.intervals.items()
        )
        print(
            f"share {share}: {v.label} ({v.reason}); {v.animals} animals; {intervals}"
        )


if __name__ == "__main__":
    main()
