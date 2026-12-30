"""Control of the divergence test: A and B at EQUAL DOSE PER POPULATION.

The first attempt (divergence_a_b.py) equalised the TOTAL current: B received I
on each of the two populations, A received 2I on a single one. The measured
population therefore received twice as much under A, and the divergence observed
could be only a dose effect.

It also checks two suspect points of the first attempt:
  - under B, the rates of the two populations were not symmetric (11.65 against
    7.46) although the stimulus is: the trials won by each are counted here;
  - under A, population 2 fell to exactly 0.000 Hz: this is confirmed or not.

Consumes: data/derived/connectivity.npz and data/raw/spine_counts.csv.
Produces: a table on standard output.
Assumption: A and B give EXACTLY I to population 1; only what population 2
            receives differs: I under B, nothing under A. Fixed seed, same noise
            for all regimes.

Usage: python scripts/preparation/divergence_controle.py
"""

from pathlib import Path

import numpy as np

from selector_or_gain.brainstem.vigilance import vigilance_current
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts
from selector_or_gain.tasks.detection import DetectionTask

ROOT = Path(__file__).resolve().parents[2]
INTENSITY = 250.0
N_TRIALS = 200
SEED = 20261222
AREA = "9/46d"
DOSES = (40.0, 70.0, 100.0, 140.0)

c = load_connectivity(ROOT / "data/derived/connectivity.npz")
spines = load_spine_counts(ROOT / "data/raw/spine_counts.csv", c.areas)
cx = Cortex(c.areas, c.fln, c.sln, rescale_spine_count(spines))
task = DetectionTask()
n = len(cx.areas)
mask = vigilance_current(c.hierarchy, 1.0)


def simulate(dose, regime):
    k = np.zeros((2, 1, n))
    k[0, 0] = dose * mask  # population 1: identical everywhere
    if regime == "B":
        k[1, 0] = dose * mask  # population 2: only under B
    stim = k.copy()
    stim[0, 0, cx.index(task.stimulus_area)] += INTENSITY
    stim[1, 0, cx.index(task.stimulus_area)] += INTENSITY
    state = cx.rest(k, dt=task.dt).repeat(N_TRIALS)
    rng = np.random.default_rng(SEED)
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


print(
    "IDENTICAL dose to population 1 in both regimes; under B "
    "population 2 receives the same dose, under A it receives nothing."
)
print(
    f"Stimulus {INTENSITY:.0f} pA on each population of V1, {N_TRIALS} trials, "
    f"seed {SEED}, area {AREA}\n"
)
print(
    f"{'dose':>6} {'regime':>7} {'r_pop1':>8} {'r_pop2':>8} {'total':>8} "
    f"{'ignited':>8} {'pop1 wins':>11} {'pop2 wins':>11} {'tie':>9}"
)
kept = {}
for dose in DOSES:
    for regime in ("B", "A"):
        r = simulate(dose, regime)
        tot = r[0] + r[1]
        w1 = (r[0] > r[1] + 1e-9).mean()
        w2 = (r[1] > r[0] + 1e-9).mean()
        print(
            f"{dose:>6.0f} {regime:>7} {r[0].mean():>8.3f} {r[1].mean():>8.3f} "
            f"{tot.mean():>8.3f} {(tot > task.hit_threshold).mean():>7.1%} "
            f"{w1:>10.1%} {w2:>10.1%} {1 - w1 - w2:>8.1%}"
        )
        kept[(dose, regime)] = r
    print()

print("A against B at equal dose, by paired trial:")
for dose in DOSES:
    a, b = kept[(dose, "A")], kept[(dose, "B")]
    for name, va, vb in (("r_pop1", a[0], b[0]), ("total", a[0] + a[1], b[0] + b[1])):
        d = va - vb
        sd = d.std(ddof=1)
        t = d.mean() / (sd / np.sqrt(N_TRIALS)) if sd > 0 else float("nan")
        print(
            f"  dose {dose:>5.0f} pA, {name:>7} : A-B = {d.mean():+8.3f} Hz, "
            f"t = {t:+7.2f}, "
            f"paired d = {d.mean() / sd if sd > 0 else float('nan'):+.3f}"
        )

print(
    f"\nUnder A, exact values of population 2 (dose 140): "
    f"min {kept[(140.0, 'A')][1].min():.6f}, max {kept[(140.0, 'A')][1].max():.6f}, "
    f"number of trials at exact zero: {(kept[(140.0, 'A')][1] == 0).sum()}/{N_TRIALS}"
)
