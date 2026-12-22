"""Effect of each modelling choice of docs/decisions.md on the detection task.

Input: data/derived/connectivity.npz and data/raw/spine_counts.csv (data/README.md).
Output: sensitivity.json in the output directory, and a table on standard output.
Assumption: one choice is changed at a time; every variant uses the same seeds.
"""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from selector_or_gain.analysis.psychometric import wilson_interval
from selector_or_gain.brainstem.vigilance import vigilance_current
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex, Parameters
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts
from selector_or_gain.tasks.detection import DetectionTask, late_activity, simulate

ROOT = Path(__file__).resolve().parents[1]
INTENSITIES = (0, 200, 250, 400)
VARIANTS = {
    "reference": {},
    "long-range inhibition as printed in Table S1": {
        "parameters": {"g_i_nmda": 10.5, "g_i_ampa": 105.0}
    },
    "equation 20 saturation": {"parameters": {"saturate_receptors_separately": True}},
    "spine count divided by maximum": {"spines": "maximum"},
    "unrounded local coupling of the authors' code": {
        "parameters": {
            "kappa_local": 0.90909,
            "g_ee_nmda_local": 484.0,
            "g_ee_ampa_local": 4840.0,
        }
    },
    "dt 0.25 ms": {"dt": 0.00025},
    "vigilance 1 pA": {"vigilance": 1.0},
    "vigilance 2 pA": {"vigilance": 2.0},
    "vigilance 5 pA": {"vigilance": 5.0},
    "vigilance 10 pA": {"vigilance": 10.0},
    "vigilance -2 pA": {"vigilance": -2.0},
    "vigilance -5 pA": {"vigilance": -5.0},
}


def run(job):
    name, intensity, seed, trials, connectivity_path, spines_path = job
    options = VARIANTS[name]
    connectivity = load_connectivity(connectivity_path)
    spines = load_spine_counts(spines_path, connectivity.areas)
    chi = (
        spines / spines.max()
        if options.get("spines") == "maximum"
        else rescale_spine_count(spines)
    )
    cortex = Cortex(
        connectivity.areas,
        connectivity.fln,
        connectivity.sln,
        chi,
        Parameters(**options.get("parameters", {})),
    )
    task = DetectionTask(dt=options.get("dt", 0.0005))
    record = ("V1", task.hit_area)
    vigilance = vigilance_current(connectivity.hierarchy, options.get("vigilance", 0.0))
    recording = simulate(cortex, task, intensity, trials, seed, vigilance, record)
    late = late_activity(recording, record, task)
    hit = late > task.hit_threshold
    low, high = wilson_interval(hit.sum(), trials)
    at_400_ms = recording.r_e[np.argmin(np.abs(recording.time - 0.4)), 0, :, 1]
    return {
        "variant": name,
        "intensity_pA": intensity,
        "trials": trials,
        "hits": int(hit.sum()),
        "wilson_95": [float(low), float(high)],
        "median_late_rate_of_hits_Hz": float(np.median(late[hit]))
        if any(hit)
        else None,
        "trials_between_5_and_25_Hz": int(((late > 5) & (late < 25)).sum()),
        "final_V1_rate_Hz": float(recording.r_e[-1, 0, :, 0].mean()),
        "disagreements_with_20_Hz_at_400_ms": int((hit != (at_400_ms > 20)).sum()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--connectivity", type=Path, default=ROOT / "data/derived/connectivity.npz"
    )
    parser.add_argument(
        "--spines", type=Path, default=ROOT / "data/raw/spine_counts.csv"
    )
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    parser.add_argument("--trials", type=int, default=200, help="per intensity")
    parser.add_argument("--seed", type=int, default=2)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    seeds = np.random.SeedSequence(args.seed).spawn(len(INTENSITIES))
    jobs = [
        (name, intensity, seed, args.trials, args.connectivity, args.spines)
        for name in VARIANTS
        for intensity, seed in zip(INTENSITIES, seeds, strict=True)
    ]
    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(run, jobs))
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "sensitivity.json").write_text(
        json.dumps({"seed": args.seed, "rows": rows}, indent=2) + "\n",
        encoding="utf-8",
    )
    for row in rows:
        low, high = row["wilson_95"]
        late = row["median_late_rate_of_hits_Hz"]
        print(
            f"{row['variant']:<46}{row['intensity_pA']:>4} pA "
            f"{row['hits'] / row['trials']:.3f} [{low:.3f}, {high:.3f}] "
            f"hits {'-' if late is None else format(late, '.1f')} Hz, "
            f"V1 {row['final_V1_rate_Hz']:.2f} Hz, "
            f"5-25 Hz: {row['trials_between_5_and_25_Hz']}, "
            f"disagree: {row['disagreements_with_20_Hz_at_400_ms']}"
        )


if __name__ == "__main__":
    main()
