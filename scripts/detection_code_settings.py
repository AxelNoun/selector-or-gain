"""Detection rate with the settings used here and with those of the authors' code.

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv (data/README.md)
          and the connectivity variant given as argument, built with the options
          that match the connectivity file of the authors.
Produces: a table on standard output, one row per configuration and intensity.
Assumption: G_I takes the value of the authors' code (decision 1) in both
            configurations. Exploratory: the configurations were compared after
            the gap with Figure 2B of the article had been seen, and the two
            intensities are a guess at those of the figure.

Usage:
    python data/build_connectivity.py WORKBOOK VARIANT.npz \
        --fln-aggregation pooled --fln-exclude SUB PIR --hierarchy-link logit
    python scripts/detection_code_settings.py VARIANT.npz [workers]
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from selector_or_gain.analysis.psychometric import wilson_interval
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex, Parameters
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts
from selector_or_gain.tasks.detection import DetectionTask, late_activity, simulate

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "data" / "derived" / "connectivity.npz"
SPINES = ROOT / "data" / "raw" / "spine_counts.csv"
# Values of the authors' code where it differs from the article (decisions 5, 7).
CODE = {
    "kappa_local": 0.90909,
    "g_ee_nmda_local": 484.0,
    "g_ee_ampa_local": 4840.0,
    "i_threshold": 252.03,
}
INTENSITIES = (200, 500)  # pA
SEEDS = (1, 11, 12)
TRIALS = 400  # per seed and intensity


def count_hits(job):
    settings, intensity, seed, variant = job
    code = settings == "code"
    connectivity = load_connectivity(variant if code else HERE)
    spines = load_spine_counts(SPINES, connectivity.areas)
    chi = spines / spines.max() if code else rescale_spine_count(spines)
    cortex = Cortex(
        connectivity.areas,
        connectivity.fln,
        connectivity.sln,
        chi,
        Parameters(**(CODE if code else {})),
    )
    task = DetectionTask()
    record = ("V1", task.hit_area)
    recording = simulate(cortex, task, intensity, TRIALS, seed, 0.0, record)
    return int((late_activity(recording, record, task) > task.hit_threshold).sum())


def main() -> None:
    variant = Path(sys.argv[1])
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    cases = [(s, i) for s in ("here", "code") for i in INTENSITIES]
    jobs = [
        (s, i, np.random.SeedSequence((seed, i)), variant)
        for s, i in cases
        for seed in SEEDS
    ]
    with ProcessPoolExecutor(workers) as pool:
        hits = np.reshape(list(pool.map(count_hits, jobs)), (len(cases), -1))
    trials = TRIALS * len(SEEDS)
    for (settings, intensity), h in zip(cases, hits, strict=True):
        low, high = wilson_interval(h.sum(), trials)
        print(
            f"{settings:5}{intensity} pA {h.sum() / trials:.3f} "
            f"[{float(low):.3f}, {float(high):.3f}] of {trials} trials, "
            f"per seed {(h / TRIALS).round(3).tolist()}"
        )


if __name__ == "__main__":
    main()
