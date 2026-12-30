"""Does the cortex have a structural bias between its two selective populations?

Under B, with a perfectly symmetric stimulus, population 1 won 52.5%, 56.0%,
60.5% and 48.0% of the trials depending on the dose (divergence_controle.py). If
this bias is real, it contaminates every measure of selectivity. It is tested
here on several seeds, with an exact binomial test.

Consumes: data/derived/connectivity.npz and data/raw/spine_counts.csv.
Produces: a table on standard output.
Assumption: without structural bias, each population wins a trial with
            probability 0.5 under a symmetric stimulus.

Usage: python scripts/preparation/symetrie_b.py
"""

from math import comb
from pathlib import Path

import numpy as np

from selector_or_gain.brainstem.vigilance import vigilance_current
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts
from selector_or_gain.tasks.detection import DetectionTask

ROOT = Path(__file__).resolve().parents[2]
INTENSITY, N_TRIALS, AREA = 250.0, 200, "9/46d"
DOSE = 70.0
SEEDS = (20261222, 7, 999331)

c = load_connectivity(ROOT / "data/derived/connectivity.npz")
spines = load_spine_counts(ROOT / "data/raw/spine_counts.csv", c.areas)
cx = Cortex(c.areas, c.fln, c.sln, rescale_spine_count(spines))
task = DetectionTask()
n = len(cx.areas)
mask = vigilance_current(c.hierarchy, 1.0)


def two_sided_binomial(k, n_, p=0.5):
    """Exact two-sided p, by summing the outcomes at least as extreme."""
    pmf = [comb(n_, i) * p**i * (1 - p) ** (n_ - i) for i in range(n_ + 1)]
    threshold = pmf[k] * (1 + 1e-9)
    return sum(x for x in pmf if x <= threshold)


def simulate(seed):
    k = np.zeros((2, 1, n))
    k[0, 0] = DOSE * mask
    k[1, 0] = DOSE * mask
    stim = k.copy()
    stim[0, 0, cx.index(task.stimulus_area)] += INTENSITY
    stim[1, 0, cx.index(task.stimulus_area)] += INTENSITY
    state = cx.rest(k, dt=task.dt).repeat(N_TRIALS)
    rng = np.random.default_rng(seed)
    onset = round(task.baseline / task.dt)
    offset = onset + round(task.stimulus_duration / task.dt)
    end = onset + round(task.after_onset / task.dt)
    start = end - round(task.hit_window / task.dt)
    j = cx.index(AREA)
    total = np.zeros((2, N_TRIALS))
    count = 0
    for i in range(end):
        state = cx.step(state, stim if onset <= i < offset else k, task.dt, rng)
        if i >= start:
            total += state.r_e[:, :, j]
            count += 1
    return total / count


print(f"Regime B, dose {DOSE:.0f} pA, symmetric stimulus, {N_TRIALS} trials per seed\n")
print(f"{'seed':>10} {'pop1 wins':>11} {'r_pop1':>8} {'r_pop2':>8} {'binomial p':>11}")
total_wins = 0
for seed in SEEDS:
    r = simulate(seed)
    k1 = int((r[0] > r[1]).sum())
    total_wins += k1
    print(
        f"{seed:>10} {k1:>5}/{N_TRIALS} {k1 / N_TRIALS:>5.1%} {r[0].mean():>8.3f} "
        f"{r[1].mean():>8.3f} {two_sided_binomial(k1, N_TRIALS):>11.4f}"
    )
n_tot = N_TRIALS * len(SEEDS)
print(
    f"\nPooled: {total_wins}/{n_tot} = {total_wins / n_tot:.1%} "
    "of wins for population 1"
)
print(f"Exact two-sided binomial p: {two_sided_binomial(total_wins, n_tot):.4f}")
print(
    "Verdict:",
    "structural bias"
    if two_sided_binomial(total_wins, n_tot) < 0.05
    else "no detectable bias; the asymmetry observed was chance",
)
