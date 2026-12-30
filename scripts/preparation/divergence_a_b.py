"""Do A and B diverge on an observable, and which one?

Consumes: data/derived/connectivity.npz and data/raw/spine_counts.csv.
Produces: a table on standard output: for an AMBIGUOUS stimulus, of equal
          intensity on the two selective populations of V1, the rates of the two
          populations in the associative area, under three regimes at EQUAL
          current budget:
            control : no brainstem current
            B       : I on E1 and I on E2 of the associative areas (global gain)
            A       : 2I on E1, 0 on E2 of the same areas (selective marking)
Assumption: A and B differ only by the DISTRIBUTION of the same total current.
            If the total activity (r1 + r2) does not differ, no non-selective
            measure (LFP, BOLD) can tell them apart: only measures decodable by
            population can. This is the point to settle.

I is taken BELOW the spontaneous flip threshold of the cortex, measured at
130-140 pA (bistabilite_cortex_b.py), so that ignition stays driven by the
stimulus. Fixed seed; the three regimes share the same seed, hence the same
noise.

Usage: python scripts/preparation/divergence_a_b.py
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
I_BRAINSTEM = 70.0  # pA per population, below the spontaneous threshold
INTENSITY = 250.0  # pA, stimulus intensity on EACH population of V1
N_TRIALS = 200
SEED = 20261222
AREA = "9/46d"

c = load_connectivity(ROOT / "data/derived/connectivity.npz")
spines = load_spine_counts(ROOT / "data/raw/spine_counts.csv", c.areas)
cx = Cortex(c.areas, c.fln, c.sln, rescale_spine_count(spines))
task = DetectionTask()
n = len(cx.areas)
mask = vigilance_current(c.hierarchy, 1.0)  # 1 on the targeted areas, 0 elsewhere


def currents(regime):
    """(2, 1, areas): constant brainstem current, per population."""
    k = np.zeros((2, 1, n))
    if regime == "B":
        k[0, 0] = I_BRAINSTEM * mask
        k[1, 0] = I_BRAINSTEM * mask
    elif regime == "A":
        k[0, 0] = 2 * I_BRAINSTEM * mask
    return k


def simulate(regime):
    const = currents(regime)
    stim = const.copy()
    stim[0, 0, cx.index(task.stimulus_area)] += INTENSITY  # stream 1
    stim[1, 0, cx.index(task.stimulus_area)] += INTENSITY  # stream 2, same strength
    state = cx.rest(const, dt=task.dt).repeat(N_TRIALS)
    rng = np.random.default_rng(SEED)
    onset = round(task.baseline / task.dt)
    offset = onset + round(task.stimulus_duration / task.dt)
    end = onset + round(task.after_onset / task.dt)
    window_start = end - round(task.hit_window / task.dt)
    j = cx.index(AREA)
    total = np.zeros((2, N_TRIALS))
    count = 0
    for i in range(end):
        state = cx.step(state, stim if onset <= i < offset else const, task.dt, rng)
        if i >= window_start:
            total += state.r_e[:, :, j]
            count += 1
    return total / count  # (2, trials): late mean rate per population


print(f"Ambiguous stimulus: {INTENSITY:.0f} pA on EACH population of V1")
print(
    f"Brainstem current: {I_BRAINSTEM:.0f} pA per population for B, "
    f"{2 * I_BRAINSTEM:.0f} pA on a single one for A (equal budget)"
)
print(f"{N_TRIALS} trials, seed {SEED}, area measured {AREA}\n")
print(
    f"{'regime':>8} {'r_E1':>8} {'r_E2':>8} {'total':>8} {'|r1-r2|':>9} "
    f"{'selectivity':>12} {'ignitions':>13}"
)
res = {}
for regime in ("control", "B", "A"):
    r = simulate(regime)
    r1, r2 = r[0].mean(), r[1].mean()
    tot = (r[0] + r[1]).mean()
    diff = np.abs(r[0] - r[1]).mean()
    sel = (np.abs(r[0] - r[1]) / np.maximum(r[0] + r[1], 1e-9)).mean()
    ignited = ((r[0] + r[1]) > task.hit_threshold).mean()
    res[regime] = dict(r=r, total=r[0] + r[1], diff=np.abs(r[0] - r[1]))
    print(
        f"{regime:>8} {r1:>8.3f} {r2:>8.3f} {tot:>8.3f} {diff:>9.3f} "
        f"{sel:>12.3f} {ignited:>12.1%}"
    )

print("\nComparison of A against B, by paired trial (same noise):")
for name, key in (
    ("total activity r1+r2", "total"),
    ("gap between populations |r1-r2|", "diff"),
):
    a, b = res["A"][key], res["B"][key]
    d = a - b
    sd = d.std(ddof=1)
    print(
        f"  {name:34} A-B = {d.mean():+8.4f} Hz  (standard deviation {sd:.4f}, "
        f"n={N_TRIALS})"
    )
    if sd > 0:
        t = d.mean() / (sd / np.sqrt(N_TRIALS))
        dz = d.mean() / sd
        print(f"  {'':34} t = {t:+.2f}, paired Cohen's d = {dz:+.3f}")
