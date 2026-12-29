"""Test 1 on Steinmetz et al. (2019): side of the stimulus on missed trials.

Consumes: data/raw/steinmetz/9974357 (see data/download_steinmetz.py)
Produces: one row per session on standard output, then the verdict of
          `presence_verdict` at shares 0.25, 0.5 and 0.75.
Assumption: the rules frozen in predictions/test-1-brainstem-specificity.md.
            A missed trial is read in two ways, both reported: stillness from
            -50 to 400 ms (the text of rule 2), or stillness and no registered
            response. The replication on detected trials (0 to 125 ms, first
            movement at 125 ms or later) is not confirmatory.

Usage: python scripts/test1_steinmetz.py [jobs]
"""

import sys
from pathlib import Path

import numpy as np

from selector_or_gain.analysis import steinmetz as sz
from selector_or_gain.analysis.decoding import corrected_score
from selector_or_gain.analysis.verdict import presence_verdict

ROOT = Path(__file__).resolve().parents[1] / "data" / "raw" / "steinmetz" / "9974357"
WINDOW = (0.0, 0.2)
SHARES = (0.25, 0.5, 0.75)
READINGS = {"stillness only": False, "stillness and no response": True}
STRICT_PER_SIDE = 12
REPLICATION_WINDOW = (0.0, 0.125)


def score_session(
    s: sz.Session, kept: np.ndarray, window: tuple[float, float], jobs: int
) -> tuple[np.ndarray, list[tuple[float, float, float]]]:
    side = (s.contrast_right[kept] > 0).astype(int)
    contrast = np.maximum(s.contrast_left, s.contrast_right)[kept]
    scores = [
        corrected_score(
            sz.spike_counts(s, region, kept, window), side, contrast, n_jobs=jobs
        )
        for region in (sz.TEGMENTUM, sz.CONTROL)
    ]
    numbers = " ".join(f"{v:.3f}" for score in scores for v in score)
    print(
        s.animal, s.date, int((side == 0).sum()), int(side.sum()), numbers, flush=True
    )
    return side, scores


def report(label: str, subset: list[tuple]) -> None:
    animals = np.array([r[0] for r in subset])
    print(f"{label}: {len(subset)} sessions, {np.unique(animals).size} animals")
    for share in SHARES:
        try:
            v = presence_verdict(
                np.array([r[1] for r in subset]),
                np.array([r[2] for r in subset]),
                animals,
                share=share,
            )
        except ValueError as error:
            print(f"  share {share}: inconclusive ({error})")
            continue
        intervals = "; ".join(
            f"{k} [{a:.3f}, {b:.3f}]" for k, (a, b) in v.intervals.items()
        )
        print(f"  share {share}: {v.label} ({v.reason}); {intervals}")


def main() -> None:
    jobs = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    sessions = [
        sz.load_session(f) for f in sorted(ROOT.glob("nicklab/Subjects/*/*/001/alf"))
    ]
    for reading, no_response in READINGS.items():
        print(f"\n== missed trial: {reading} ==")
        print("animal date left right score_MRN raw null score_VISp raw null")
        rows = []
        for s in sessions:
            if not sz.enters(s, no_response=no_response):
                continue
            kept = sz.missed(s, no_response=no_response)
            side, scores = score_session(s, kept, WINDOW, jobs)
            strict = min(np.bincount(side, minlength=2)) >= STRICT_PER_SIDE
            rows.append((s.animal, scores[0][0], scores[1][0], strict))
        report("rule of record", rows)
        report(f"{STRICT_PER_SIDE} on each side", [r for r in rows if r[3]])

    print("\n== replication, not confirmatory: detected trials, 0 to 125 ms ==")
    print("animal date left right score_MRN raw null score_VISp raw null")
    rows = []
    for s in sessions:
        counts = sz.region_counts(s)
        if min(counts.get(sz.TEGMENTUM, 0), counts.get(sz.CONTROL, 0)) < sz.MIN_UNITS:
            continue
        kept = sz.detected(s)
        per_side = np.bincount((s.contrast_right[kept] > 0).astype(int), minlength=2)
        if per_side.sum() < sz.MIN_MISSED or per_side.min() < sz.MIN_MISSED_PER_SIDE:
            print(s.animal, s.date, *per_side.tolist(), "too few trials")
            continue
        _, scores = score_session(s, kept, REPLICATION_WINDOW, jobs)
        rows.append((s.animal, scores[0][0], scores[1][0]))
    report("detected trials", rows)


if __name__ == "__main__":
    main()
