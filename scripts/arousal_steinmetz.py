"""Tests 1 and 2 on Steinmetz et al. (2019) with pupil area as a covariate.

Consumes: data/raw/steinmetz/9974357 (see data/download_steinmetz.py)
Produces: one row per session on standard output: the area under the ROC curve
          of pupil area alone for the decoded label, then the null-corrected
          score of each region once pupil area is regressed out of the spike
          counts inside each training fold.
Assumption: arousal is read as the mean pupil area over the 200 ms before the
            stimulus. Blinks are not removed: most sessions have no blink file.
            Secondary analysis without a verdict, coded after the scores of
            scripts/test1_steinmetz.py and scripts/test2_steinmetz.py were read.

Usage: python scripts/arousal_steinmetz.py [jobs]
"""

import sys
from pathlib import Path

import numpy as np
from scipy.stats import mannwhitneyu

from selector_or_gain.analysis import steinmetz as sz
from selector_or_gain.analysis.decoding import corrected_score

ROOT = Path(__file__).resolve().parents[1] / "data" / "raw" / "steinmetz" / "9974357"
PUPIL_WINDOW = (-0.2, 0.0)
SIDE_WINDOW = (0.0, 0.2)
DETECTION_WINDOW = (0.0, 0.125)
MOTOR = "MOs"
MIN_TRIALS = 12
READINGS = {"stillness only": False, "stillness and no response": True}


def row(
    s: sz.Session,
    kept: np.ndarray,
    label: np.ndarray,
    strata: np.ndarray,
    features: dict[str, np.ndarray],
    jobs: int,
) -> None:
    pupil = sz.pupil_area(s, kept, PUPIL_WINDOW)
    auc = mannwhitneyu(pupil[label == 1], pupil[label == 0]).statistic / (
        int(label.sum()) * int((label == 0).sum())
    )
    scores = [
        corrected_score(
            np.column_stack([pupil, x]), label, strata, n_jobs=jobs, covariates=1
        )[0]
        for x in features.values()
    ]
    print(
        s.animal,
        s.date,
        int((label == 0).sum()),
        int(label.sum()),
        f"{auc:.3f}",
        " ".join(f"{v:.3f}" for v in scores),
        flush=True,
    )


def main() -> None:
    jobs = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    sessions = [
        sz.load_session(f) for f in sorted(ROOT.glob("nicklab/Subjects/*/*/001/alf"))
    ]
    scale = (DETECTION_WINDOW[1] - DETECTION_WINDOW[0]) / (
        PUPIL_WINDOW[1] - PUPIL_WINDOW[0]
    )
    for reading, no_response in READINGS.items():
        print(f"\n== test 1, side of the stimulus on missed trials: {reading} ==")
        print(f"animal date left right pupil_auc {sz.TEGMENTUM} {sz.CONTROL}")
        for s in sessions:
            if not sz.enters(s, no_response=no_response):
                continue
            kept = sz.missed(s, no_response=no_response)
            side = (s.contrast_right[kept] > 0).astype(int)
            contrast = np.maximum(s.contrast_left, s.contrast_right)[kept]
            features = {
                region: sz.spike_counts(s, region, kept, SIDE_WINDOW)
                for region in (sz.TEGMENTUM, sz.CONTROL)
            }
            row(s, kept, side, contrast, features, jobs)

        print(f"\n== test 2, detected against missed trials: {reading} ==")
        print(f"animal date missed detected pupil_auc {sz.TEGMENTUM} {MOTOR}")
        for s in sessions:
            counts = sz.region_counts(s)
            if min(counts.get(sz.TEGMENTUM, 0), counts.get(MOTOR, 0)) < sz.MIN_UNITS:
                continue
            hit, miss = sz.detected(s), sz.missed(s, no_response=no_response)
            if min(hit.sum(), miss.sum()) < MIN_TRIALS:
                continue
            kept = hit | miss
            condition = (s.contrast_right - s.contrast_left)[kept]
            features = {
                region: sz.spike_counts(s, region, kept, DETECTION_WINDOW)
                - scale * sz.spike_counts(s, region, kept, PUPIL_WINDOW)
                for region in (sz.TEGMENTUM, MOTOR)
            }
            row(s, kept, hit[kept].astype(int), condition, features, jobs)


if __name__ == "__main__":
    main()
