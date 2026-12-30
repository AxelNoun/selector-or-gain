"""Replication of test 1 on the IBL data with pupil diameter as a covariate.

Consumes: data/raw/ibl, data/derived/ibl (see data/download_ibl.py),
          data/derived/ibl_pupil (see data/download_ibl_pupil.py) and
          results/test1_ibl_scores.tsv (see scripts/test1_ibl.py)
Produces: results/arousal_ibl_scores.tsv, one row per region and session;
          results/arousal_ibl_same_trials.tsv, the score without the covariate
          on the trials kept, for the sessions that lose trials; and on
          standard output the same rows, the Student interval of each region on
          animal means, the interval of the change from the score without the
          covariate on the same trials, and what `presence_verdict` returns
          with the covariate and, on the same trials, without it. Each row is
          also written to standard error as it is computed.
Assumption: arousal is read as the mean pupil diameter over the 200 ms before
            the stimulus, as in scripts/arousal_steinmetz.py, and regressed out
            of the spike counts inside each training fold. The detected trials
            without a diameter are left out; a session enters when those that
            remain still pass the floors of scripts/test1_ibl.py. Secondary
            analysis without a verdict, coded after the scores of
            scripts/test1_ibl.py were read.

A session that loses no trial has, without the covariate, the score of
scripts/test1_ibl.py: same trials and same pseudo-sessions. A row already in a
file of scores is not computed again; delete the files to recompute everything.

Usage: python scripts/arousal_ibl.py [jobs]
"""

import sys
from pathlib import Path

import numpy as np
from scipy.stats import mannwhitneyu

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
PUPIL = ROOT / "data" / "derived" / "ibl_pupil"
WITHOUT = ROOT / "results" / "test1_ibl_scores.tsv"
SCORES = ROOT / "results" / "arousal_ibl_scores.tsv"
SAME_TRIALS = ROOT / "results" / "arousal_ibl_same_trials.tsv"
SHARES = (0.25, 0.5, 0.75)
REGIONS = (ibl.TEGMENTUM, ibl.CONTROL, *ibl.REPORTED)
HEADER = (
    "region\tsession\tanimal\tunits\tleft\tright\tno_pupil\tredrawn\tpupil_auc"
    "\tscore\traw\tnull"
)
SCORE = HEADER.split("\t").index("score")


def kept_trials(tables: ibl.Tables, eid: str) -> tuple[np.ndarray, np.ndarray] | None:
    """Detected trials that have a pupil diameter, and that diameter."""
    stored = PUPIL / f"{eid}.npz"
    if not stored.exists():
        return None
    pupil = np.load(stored)["pupil"]
    kept = ibl.detected(tables.session_trials(eid)) & ~np.isnan(pupil)
    return kept, pupil[kept]


def enough(side: np.ndarray) -> bool:
    per_side = np.bincount(side, minlength=2)
    return (
        per_side.sum() >= ibl.MIN_DETECTED
        and per_side.min() >= ibl.MIN_DETECTED_PER_SIDE
    )


def score(
    tables: ibl.Tables,
    region: str,
    eid: str,
    order: int,
    jobs: int,
    covariate: bool = True,
) -> str:
    trials = tables.session_trials(eid)
    kept, pupil = kept_trials(tables, eid)
    side = ibl.right_side(trials)[kept]
    stored = np.load(DERIVED / f"{eid}.npz")
    counts = stored["counts"][:, stored["regions"] == region][kept].astype(float)
    auc = mannwhitneyu(pupil[side == 1], pupil[side == 0]).statistic / (
        int(side.sum()) * int((side == 0).sum())
    )
    # Same stream as scripts/test1_ibl.py: the pseudo-sessions are the same
    # ones, read on the trials kept here.
    rng = np.random.default_rng([SEED, order])
    null, redrawn = ibl.null_sides(kept.size, kept, PERMUTATIONS, rng, OUTER_FOLDS)
    if not covariate:
        numbers = corrected_score_against(counts, side, null, n_jobs=jobs)
        return "\t".join([region, eid] + [f"{v:.4f}" for v in numbers])
    numbers = corrected_score_against(
        np.column_stack([pupil, counts]), side, null, n_jobs=jobs, covariates=1
    )
    per_side = np.bincount(side, minlength=2)
    no_pupil = int(ibl.detected(trials).sum() - kept.sum())
    return "\t".join(
        [region, eid, tables.subject[eid], str(counts.shape[1])]
        + [str(per_side[0]), str(per_side[1]), str(no_pupil), str(redrawn)]
        + [f"{auc:.4f}"]
        + [f"{v:.4f}" for v in numbers]
    )


def interval(scores: np.ndarray, animals: np.ndarray) -> str:
    label = f"{scores.size} sessions, {np.unique(animals).size} animals"
    try:
        low, high = direction_verdict(scores, animals).intervals["difference"]
    except ValueError:
        return f"{label}, no interval below three animals"
    return f"{label}, mean per animal in [{low:.3f}, {high:.3f}]"


def main() -> None:
    jobs = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    tables = ibl.load_tables(RAW)
    order = {eid: k for k, eid in enumerate(sorted(tables.subject))}
    without = {
        tuple(r[:2]): float(r[7])
        for r in (x.split("\t") for x in WITHOUT.read_text().splitlines()[1:])
    }
    if not SCORES.exists():
        SCORES.write_text(HEADER + "\n")
    done = {tuple(line.split("\t")[:2]) for line in SCORES.read_text().splitlines()}
    left_out = []
    for region, eid in without:
        found = kept_trials(tables, eid)
        if found is None:
            left_out.append(f"{region} {eid}: no pupil file")
        elif not enough(ibl.right_side(tables.session_trials(eid))[found[0]]):
            left_out.append(f"{region} {eid}: too few trials with a diameter")
        elif (region, eid) not in done:
            row = score(tables, region, eid, order[eid], jobs)
            with SCORES.open("a") as stream:
                stream.write(row + "\n")
            print(row, file=sys.stderr, flush=True)

    rows = [line.split("\t") for line in SCORES.read_text().splitlines()[1:]]
    if not SAME_TRIALS.exists():
        SAME_TRIALS.write_text("region\tsession\tscore\traw\tnull\n")
    same = {
        tuple(r[:2]): float(r[2])
        for r in (x.split("\t") for x in SAME_TRIALS.read_text().splitlines()[1:])
    }
    for r in rows:
        key = (r[0], r[1])
        if int(r[6]) > 0 and key not in same:
            row = score(tables, r[0], r[1], order[r[1]], jobs, covariate=False)
            with SAME_TRIALS.open("a") as stream:
                stream.write(row + "\n")
            print(row, file=sys.stderr, flush=True)
            same[key] = float(row.split("\t")[2])
    without.update(same)
    print(SCORES.read_text().replace("\t", " | "))
    print("== without the covariate, on the trials kept, sessions that lose trials ==")
    print(SAME_TRIALS.read_text().replace("\t", " | "))
    print(f"== left out: {len(left_out)} of {len(without)} rows ==")
    print("\n".join(left_out))
    dropped = sum(int(r[6]) for r in rows if r[0] == ibl.TEGMENTUM)
    print(f"\ndetected trials without a diameter in the kept {ibl.TEGMENTUM} sessions:")
    print(dropped)
    aucs = np.array([float(r[8]) for r in rows if r[0] == ibl.TEGMENTUM])
    print(
        f"pupil alone for the side, area under the ROC curve over the "
        f"{ibl.TEGMENTUM} sessions: mean {aucs.mean():.3f}, "
        f"{aucs.min():.3f} to {aucs.max():.3f}"
    )

    print("\n== intervals at 98.75% on animal means, no verdict ==")
    for region in REGIONS:
        mine = [r for r in rows if r[0] == region]
        scores = np.array([float(r[SCORE]) for r in mine])
        animals = np.array([r[2] for r in mine])
        change = scores - np.array([without[tuple(r[:2])] for r in mine])
        print(
            f"{region}: score with the covariate: {interval(scores, animals)}; "
            f"change without it, same trials: {interval(change, animals)}"
        )

    pair = [r for r in rows if r[0] in (ibl.TEGMENTUM, ibl.CONTROL)]
    animals = np.array([r[2] for r in pair])
    regions = np.array([r[0] for r in pair])
    # The second reading separates what the covariate changes from what the
    # sessions and trials lost for want of a diameter change.
    readings = {
        "with the covariate": [float(r[SCORE]) for r in pair],
        "without it, same trials": [without[tuple(r[:2])] for r in pair],
    }
    for name, values in readings.items():
        print(f"\n== rule of test 1 {name}, not a verdict of record ==")
        values = np.array(values)
        tegmentum = np.where(regions == ibl.TEGMENTUM, values, np.nan)
        control = np.where(regions == ibl.CONTROL, values, np.nan)
        for share in SHARES:
            v = presence_verdict(tegmentum, control, animals, share=share)
            intervals = "; ".join(
                f"{k} [{a:.3f}, {b:.3f}]" for k, (a, b) in v.intervals.items()
            )
            print(
                f"share {share}: {v.label} ({v.reason}); {v.animals} animals; "
                f"{intervals}"
            )


if __name__ == "__main__":
    main()
