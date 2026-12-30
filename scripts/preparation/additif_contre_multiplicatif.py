"""Would a multiplicative marking change the slope of the detection curve?

Consumes: data/derived/connectivity.npz and data/raw/spine_counts.csv.
Produces: the probability that the marked population ignites as a function of
          stimulus intensity, under two forms of marking, the multiplicative
          factor being first fitted to match the additive one at a reference
          intensity.
Assumption: decision 12 of the repository retains an ADDITIVE marking and rejects
            the multiplicative one on the ground that it would also change the
            slope, mixing selection and gain in one mechanism. That claim was
            inferred: this script puts it to the test.

The multiplicative gain is applied to the total current of the marked population
in the same areas as the additive marking, by subclassing the cortex; nothing is
added to the package, whose model stays additive.

Usage: python scripts/preparation/additif_contre_multiplicatif.py
       Takes about ten minutes.
"""

from pathlib import Path

import numpy as np

from selector_or_gain.brainstem.selection import selection_current
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts
from selector_or_gain.tasks.detection import DetectionTask

ROOT = Path(__file__).resolve().parents[2]
AMPLITUDE = 50.0  # pA: 47% detection, middle of the curve (fenetre_amplitude.py)
INTENSITIES = (150.0, 200.0, 250.0, 300.0, 350.0, 400.0)
REFERENCE = 250.0  # intensity at which the two forms are matched
N_TRIALS = 60
SEED = 20261222
AREA = "9/46d"


class SelectiveGainCortex(Cortex):
    """Cortex in which one population has its total current multiplied."""

    def __init__(self, *args, gain_mask=None, gain=1.0, **kwargs):
        super().__init__(*args, **kwargs)
        self._gain_mask = gain_mask
        self._gain = gain

    def currents(self, state, external_e):
        i_e, i_i = super().currents(state, external_e)
        factor = np.ones_like(i_e)
        factor[0] = 1.0 + (self._gain - 1.0) * self._gain_mask
        return i_e * factor, i_i


def build(gain=None, mask=None):
    c = load_connectivity(ROOT / "data/derived/connectivity.npz")
    spines = load_spine_counts(ROOT / "data/raw/spine_counts.csv", c.areas)
    chi = rescale_spine_count(spines)
    if gain is None:
        return c, Cortex(c.areas, c.fln, c.sln, chi)
    return c, SelectiveGainCortex(c.areas, c.fln, c.sln, chi, gain_mask=mask, gain=gain)


def measure(cortex, constant, intensity, task):
    """Probability that the marked population crosses the ignition threshold."""
    stim = constant.copy()
    stim[0, 0, cortex.index(task.stimulus_area)] += intensity
    stim[1, 0, cortex.index(task.stimulus_area)] += intensity
    # rest on a single trial, then repeat: otherwise the noise would stay common
    # to every trial and the N trials would be the same trial N times (pitfall of
    # 2026-12-22).
    state = cortex.rest(constant[:, :1], duration=3.0, dt=task.dt).repeat(N_TRIALS)
    rng = np.random.default_rng(SEED)
    onset = round(task.baseline / task.dt)
    offset = onset + round(task.stimulus_duration / task.dt)
    end = onset + round(task.after_onset / task.dt)
    start = end - round(task.hit_window / task.dt)
    j = cortex.index(AREA)
    total = np.zeros((2, N_TRIALS))
    count = 0
    for i in range(end):
        state = cortex.step(
            state, stim if onset <= i < offset else constant, task.dt, rng
        )
        if i >= start:
            total += state.r_e[:, :, j]
            count += 1
    r = total / count
    return float((r[0] > task.hit_threshold).mean()), float(r[0].mean())


if __name__ == "__main__":
    task = DetectionTask()
    c, additive_cortex = build()
    mask = selection_current(c.hierarchy, 1.0, 0)[0]
    additive = selection_current(c.hierarchy, AMPLITUDE, 0)[:, None, :]
    zero = np.zeros_like(additive)

    target = measure(additive_cortex, additive, REFERENCE, task)[0]
    print(f"Additive {AMPLITUDE:.0f} pA: ignition {target:.1%} at {REFERENCE:.0f} pA\n")
    print("Fit of the multiplicative factor at this reference:")
    best, smallest_gap = None, None
    for gain in (1.02, 1.05, 1.08, 1.12, 1.16, 1.20):
        _, cx = build(gain=gain, mask=mask)
        p = measure(cx, zero, REFERENCE, task)[0]
        print(f"  gain {gain:.2f} -> {p:.1%}")
        if smallest_gap is None or abs(p - target) < smallest_gap:
            best, smallest_gap = gain, abs(p - target)
    print(f"\nRetained factor: {best:.2f} (gap {smallest_gap:.1%} at the reference)\n")

    _, multiplicative_cortex = build(gain=best, mask=mask)
    print(f"{'intensity':>10} {'additive':>10} {'multiplicative':>15}")
    curves = {"additive": [], "multiplicative": []}
    for intensity in INTENSITIES:
        pa = measure(additive_cortex, additive, intensity, task)[0]
        pm = measure(multiplicative_cortex, zero, intensity, task)[0]
        curves["additive"].append(pa)
        curves["multiplicative"].append(pm)
        print(f"{intensity:>10.0f} {pa:>10.1%} {pm:>15.1%}")

    a = np.array(curves["additive"])
    m = np.array(curves["multiplicative"])
    x = np.array(INTENSITIES)
    print(f"\nLargest gap between the two curves: {np.abs(a - m).max():.1%}")
    print(
        f"Central slope (per 100 pA), additive       : "
        f"{100 * np.gradient(a, x)[len(x) // 2]:.3f}"
    )
    print(
        f"Central slope (per 100 pA), multiplicative : "
        f"{100 * np.gradient(m, x)[len(x) // 2]:.3f}"
    )
