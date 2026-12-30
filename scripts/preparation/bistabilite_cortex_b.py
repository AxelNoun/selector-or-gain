"""Is the cortex of B bistable without any brainstem switch?

Consumes: data/derived/connectivity.npz and data/raw/spine_counts.csv.
Produces: a table on standard output: the rate of 9/46d at equilibrium, going up
          and then down the vigilance current, the state being carried from one
          plateau to the next.
Assumption: if the two branches differ, the hysteresis is already in the cortex
            alone, and reproducing a flip does not support A.
Without noise, to isolate the deterministic bistability. Durations in seconds.

Usage: python scripts/preparation/bistabilite_cortex_b.py
       The run of 2026-12-22 used OPENBLAS_NUM_THREADS=1 and took about four
       minutes.
"""

from pathlib import Path

import numpy as np

from selector_or_gain.brainstem.vigilance import vigilance_current
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts

ROOT = Path(__file__).resolve().parents[2]
DT = 0.0005  # s
SETTLE = 15.0  # s per plateau, to rule out non-convergence
STEP = 10.0  # pA
MAXIMUM = 300.0

c = load_connectivity(ROOT / "data/derived/connectivity.npz")
spines = load_spine_counts(ROOT / "data/raw/spine_counts.csv", c.areas)
cx = Cortex(c.areas, c.fln, c.sln, rescale_spine_count(spines))
j, k = cx.index("9/46d"), cx.index("V1")
plateaus = np.arange(90.0, MAXIMUM + STEP, STEP)


def equilibrium(state, amplitude):
    ext = np.zeros((2, 1, len(cx.areas))) + vigilance_current(c.hierarchy, amplitude)
    for _ in range(round(SETTLE / DT)):
        state = cx.step(state, ext, DT, None)
    return state, float(state.r_e[0, 0, j]), float(state.r_e[0, 0, k])


state = cx.rest(0.0, dt=DT)
for _ in range(round(SETTLE / DT)):  # bring the state to the first plateau
    state = cx.step(
        state,
        np.zeros((2, 1, len(cx.areas))) + vigilance_current(c.hierarchy, 90.0),
        DT,
        None,
    )
rising = {}
for a in plateaus:
    state, r, v = equilibrium(state, a)
    rising[a] = (r, v)
print(
    f"{'I_vig (pA)':>10} {'9/46d up':>14} {'9/46d down':>17} {'V1 up':>11} {'gap':>10}"
)
falling = {}
for a in plateaus[::-1]:
    state, r, _ = equilibrium(state, a)
    falling[a] = r
for a in plateaus:
    rm, vm = rising[a]
    print(
        f"{a:>10.0f} {rm:>14.4f} {falling[a]:>17.4f} {vm:>11.4f}"
        f" {abs(falling[a] - rm):>10.2e}"
    )
gap = max(abs(falling[a] - rising[a][0]) for a in plateaus)
print(f"\nLargest gap between the two branches: {gap:.3e} Hz")
# A gap between branches signals multistability, not hysteresis: the latter
# requires in addition that the HIGH branch holds BELOW the rising threshold.
HIGH = 10.0  # Hz, separates the two states; the transition is sharp (1 -> 19 Hz)
rising_threshold = min((a for a in plateaus if rising[a][0] >= HIGH), default=None)
print(f"Rising threshold: {rising_threshold} pA")
if gap > 0.1:
    print(f"Multistability: the state reached depends on history (gap {gap:.2f} Hz).")
# Hysteresis = the falling branch stays HIGH strictly BELOW the rising threshold.
# Comparing only the last low plateau would be an artefact: two adjacent plateaus
# bracket the same threshold in both directions.
if rising_threshold is None:
    print("No transition in the range swept.")
else:
    below = [a for a in plateaus if a < rising_threshold - 1e-9]
    high_when_falling = [a for a in below if falling[a] >= HIGH]
    if high_when_falling:
        print(
            f"Hysteresis: high branch held down to {min(high_when_falling):.0f} pA "
            f"going down, against {rising_threshold:.0f} pA going up."
        )
    else:
        print(
            "No hysteresis: the descent flips back in the same interval "
            f"as the rise ([{rising_threshold - (plateaus[1] - plateaus[0]):.0f}, "
            f"{rising_threshold:.0f}] pA)."
        )
