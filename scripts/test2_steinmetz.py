"""Test 2, stage 1, on Steinmetz et al. (2019): detected against missed trials.

Consumes: data/raw/steinmetz/9974357 (see data/download_steinmetz.py)
Produces: one row per session on standard output, then the verdict of
          `presence_verdict`. Stage 2 (latencies) runs only after "for A".
Assumption: the rules frozen in predictions/test-2-temporal-order.md. Spike
            counts from 0 to 125 ms minus the rate of the 200 ms before the
            stimulus; the score of that baseline alone is printed beside it.
            The null permutes the labels within stimulus condition (side and
            contrast), which the frozen file does not specify.
            Second reading, without a verdict: the window of a detected trial
            runs to 25 ms before its movement onset, and a missed trial takes
            the window of a detected trial of the session drawn at random.

Usage: python scripts/test2_steinmetz.py [jobs]
"""

import sys
from pathlib import Path

import numpy as np

from selector_or_gain.analysis import steinmetz as sz
from selector_or_gain.analysis.decoding import corrected_score
from selector_or_gain.analysis.verdict import presence_verdict

ROOT = Path(__file__).resolve().parents[1] / "data" / "raw" / "steinmetz" / "9974357"
WINDOW = (0.0, 0.125)
BASELINE = (-0.2, 0.0)
CONTROL = "MOs"
MIN_TRIALS = 12
MARGIN = 0.025  # s before movement onset, second reading
WINDOW_SEED = 20261229
READINGS = {"stillness only": False, "stillness and no response": True}


def main() -> None:
    jobs = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    sessions = [
        sz.load_session(f) for f in sorted(ROOT.glob("nicklab/Subjects/*/*/001/alf"))
    ]
    scale = (WINDOW[1] - WINDOW[0]) / (BASELINE[1] - BASELINE[0])
    for reading, no_response in READINGS.items():
        print(f"\n== missed trial: {reading} ==")
        print(
            "animal date detected missed | MRN score raw null baseline extended"
            " | MOs score raw null baseline extended"
        )
        rows = []
        for s in sessions:
            counts = sz.region_counts(s)
            hit, miss = sz.detected(s), sz.missed(s, no_response=no_response)
            if min(counts.get(sz.TEGMENTUM, 0), counts.get(CONTROL, 0)) < sz.MIN_UNITS:
                continue
            if min(hit.sum(), miss.sum()) < MIN_TRIALS:
                print(
                    s.animal, s.date, int(hit.sum()), int(miss.sum()), "too few trials"
                )
                continue
            kept = hit | miss
            label = hit[kept].astype(int)
            condition = (s.contrast_right - s.contrast_left)[kept]
            stop = sz.turn_latency(s)[kept] - MARGIN
            draw = np.random.default_rng(WINDOW_SEED).choice(
                stop[label == 1], size=int((label == 0).sum())
            )
            stop[label == 0] = draw
            if not np.all(np.isfinite(stop)):
                raise SystemExit(f"{s.animal} {s.date}: a window has no end")
            line, scores = [], []
            for region in (sz.TEGMENTUM, CONTROL):
                before = sz.spike_counts(s, region, kept, BASELINE)
                after = sz.spike_counts(s, region, kept, WINDOW) - scale * before
                score = corrected_score(after, label, condition, n_jobs=jobs)
                base = corrected_score(before, label, condition, n_jobs=jobs)[0]
                # Rates over windows of unequal length, on the scale of counts.
                long = sz.spike_counts(s, region, kept, (0.0, stop))
                long = (long / stop[:, None]) * (WINDOW[1] - WINDOW[0]) - scale * before
                extended = corrected_score(long, label, condition, n_jobs=jobs)[0]
                scores.append(score[0])
                line.append(" ".join(f"{v:.3f}" for v in (*score, base, extended)))
            rows.append((s.animal, *scores))
            print(
                s.animal,
                s.date,
                int(hit.sum()),
                int(miss.sum()),
                "|",
                " | ".join(line),
                flush=True,
            )
        animals = np.array([r[0] for r in rows])
        print(f"{len(rows)} sessions, {np.unique(animals).size} animals")
        try:
            v = presence_verdict(
                np.array([r[1] for r in rows]), np.array([r[2] for r in rows]), animals
            )
        except ValueError as error:
            print(f"stage 1: inconclusive ({error})")
            continue
        intervals = "; ".join(
            f"{k} [{a:.3f}, {b:.3f}]" for k, (a, b) in v.intervals.items()
        )
        print(f"stage 1: {v.label} ({v.reason}); {intervals}")


if __name__ == "__main__":
    main()
