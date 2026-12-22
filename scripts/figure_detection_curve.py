"""Detection curve of the shared cortex, to compare with Klatzmann et al. (2025).

Input: data/derived/connectivity.npz and data/raw/spine_counts.csv (data/README.md).
Output: detection_curve.json, .pdf and .png in the output directory.
Assumption: trials are independent and start from the noise-free rest state.
"""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from selector_or_gain.analysis.psychometric import fit_logistic, wilson_interval
from selector_or_gain.brainstem.vigilance import vigilance_current
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts
from selector_or_gain.tasks.detection import DetectionTask, late_activity, simulate

ROOT = Path(__file__).resolve().parents[1]
INTENSITIES = (0, 100, 150, 175, 200, 225, 250, 275, 300, 350, 400, 500)
SHOWN = (200, 250, 300)  # intensities of Figure 1B in the article
RECORD = ("V1", "9/46d")

INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e1e0d9"
BLUES = dict(zip(SHOWN, ("#86b6ef", "#2a78d6", "#104281"), strict=True))


def run_intensity(job):
    cortex, task, intensity, n_trials, seed, vigilance, initial = job
    recording = simulate(
        cortex, task, intensity, n_trials, seed, vigilance, RECORD, initial=initial
    )
    late = late_activity(recording, RECORD, task)
    hit = late > task.hit_threshold
    e1 = recording.r_e[:, 0]
    means = {
        name: e1[:, chosen].mean(axis=1) if chosen.any() else None
        for name, chosen in (("hit", hit), ("miss", ~hit))
    }
    return recording.time, late, hit, means


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.xaxis.label.set_color(INK)
    ax.yaxis.label.set_color(INK)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def draw(results, summary, task, path):
    fig, axes = plt.subplots(2, 3, figsize=(10, 6), layout="constrained")
    peak = max(
        trace[:, column].max()
        for intensity in SHOWN
        for trace in results[intensity][3].values()
        if trace is not None
        for column in range(2)
    )
    for row, outcome in enumerate(("hit", "miss")):
        for column, area in enumerate(RECORD):
            ax = axes[row, column]
            style(ax)
            ax.axvspan(0, task.stimulus_duration * 1e3, color=GRID, linewidth=0)
            for intensity in SHOWN:
                time, _, _, means = results[intensity]
                if means[outcome] is not None:
                    ax.plot(
                        time * 1e3,
                        means[outcome][:, column],
                        color=BLUES[intensity],
                        linewidth=2,
                        label=f"{intensity} pA",
                    )
            ax.set(
                title=f"{area}, {'hits' if outcome == 'hit' else 'misses'}",
                xlim=(-100, 500),
                ylim=(0, peak * 1.05),
                xlabel="Time from stimulus onset (ms)",
                ylabel="Mean rate of E1 (Hz)",
            )
    axes[0, 1].legend(frameon=False, fontsize=8, title="Stimulus", title_fontsize=8)

    ax = axes[0, 2]
    style(ax)
    x = np.array(summary["intensity_pA"])
    rate = np.array(summary["detection_rate"])
    low, high = np.array(summary["wilson_95"]).T
    fine = np.linspace(x.min(), x.max(), 400)
    fit = summary["logistic"]
    curve = fit["upper"] / (1 + np.exp(-fit["slope"] * (fine - fit["midpoint"])))
    ax.plot(fine, curve, color=MUTED, linewidth=1.5, label="Logistic fit")
    ax.errorbar(
        x,
        rate,
        yerr=np.maximum([rate - low, high - rate], 0),
        fmt="o",
        color=BLUES[250],
        markersize=6,
        markeredgecolor="white",
        elinewidth=1.5,
        label="Simulation, 95% CI",
    )
    ax.set(
        title="Detection rate",
        ylim=(-0.03, 1.03),
        xlabel="Stimulus intensity (pA)",
        ylabel="Proportion of hits",
    )
    ax.legend(frameon=False, fontsize=8, loc="upper left")

    ax = axes[1, 2]
    style(ax)
    late = results[250][1]
    bins = np.arange(0, max(late.max(), task.hit_threshold) + 2, 1)
    ax.hist(late, bins=bins, color=BLUES[250], edgecolor="white", linewidth=0.5)
    ax.axvline(task.hit_threshold, color=MUTED, linewidth=1, linestyle="--")
    ax.annotate(
        "hit criterion",
        (task.hit_threshold, 0.92),
        xycoords=("data", "axes fraction"),
        xytext=(4, 0),
        textcoords="offset points",
        fontsize=8,
        color=MUTED,
    )
    ax.set(
        title="Late activity in 9/46d, 250 pA",
        xlabel="Mean rate over the last 500 ms (Hz)",
        ylabel="Trials",
    )
    for ax in axes.flat:
        ax.title.set(fontsize=10, color=INK)
    for suffix in ("pdf", "png"):
        fig.savefig(path.with_suffix(f".{suffix}"), dpi=200)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--connectivity", type=Path, default=ROOT / "data/derived/connectivity.npz"
    )
    parser.add_argument(
        "--spines", type=Path, default=ROOT / "data/raw/spine_counts.csv"
    )
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    parser.add_argument("--trials", type=int, default=400, help="per intensity")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--vigilance", type=float, default=0.0, help="pA")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    connectivity = load_connectivity(args.connectivity)
    spines = load_spine_counts(args.spines, connectivity.areas)
    cortex = Cortex(
        connectivity.areas,
        connectivity.fln,
        connectivity.sln,
        rescale_spine_count(spines),
    )
    vigilance = vigilance_current(connectivity.hierarchy, args.vigilance)
    task = DetectionTask()
    initial = cortex.rest(vigilance, dt=task.dt)
    seeds = np.random.SeedSequence(args.seed).spawn(len(INTENSITIES))
    jobs = [
        (cortex, task, intensity, args.trials, seed, vigilance, initial)
        for intensity, seed in zip(INTENSITIES, seeds, strict=True)
    ]
    with ProcessPoolExecutor(args.workers) as pool:
        results = dict(zip(INTENSITIES, pool.map(run_intensity, jobs), strict=True))

    hits = np.array([results[i][2].sum() for i in INTENSITIES])
    trials = np.full(len(INTENSITIES), args.trials)
    fit = fit_logistic(np.array(INTENSITIES), hits, trials)
    summary = {
        "seed": args.seed,
        "vigilance_pA": args.vigilance,
        "trials_per_intensity": args.trials,
        "intensity_pA": list(INTENSITIES),
        "hits": hits.tolist(),
        "detection_rate": (hits / trials).tolist(),
        "wilson_95": np.transpose(wilson_interval(hits, trials)).tolist(),
        "logistic": {
            "midpoint": fit.midpoint,
            "slope": fit.slope,
            "upper": fit.upper,
            "deviance": fit.deviance,
            "degrees_of_freedom": fit.degrees_of_freedom,
            "p_value": fit.p_value,
        },
    }
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / "detection_curve"
    path.with_suffix(".json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    draw(results, summary, task, path)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
