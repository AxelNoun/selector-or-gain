"""At which amplitude does each model select without igniting the cortex?

Consumes: data/derived/connectivity.npz and data/raw/spine_counts.csv.
Produces: for both models, the probability of ignition WITH and WITHOUT
          stimulus, as a function of the amplitude per population, plus the rate
          of the two populations and how often the first one wins.
Assumption: an amplitude is usable only if the model does not ignite the cortex
            on its own. An ignition that owes nothing to the stimulus is not a
            detection, and a prediction built on it would not be about
            perception.

WARNING, pitfall fixed on 2026-12-22. A first version passed to `cortex.rest` a
current already repeated over the trials: the rates were broadcast to the right
shape but the noise stayed that of a single trial, so that the N trials were the
same trial N times, with no variability at all. The probabilities were then 0% or
100% by construction and detection looked non-monotonic in amplitude. The package
now raises an error in that case, and the correct protocol, used here, is `rest`
on a single trial followed by `repeat`.

Usage: python scripts/preparation/fenetre_amplitude.py
       Takes about ten minutes.
"""

from pathlib import Path

import numpy as np

from selector_or_gain.brainstem.selection import selection_current
from selector_or_gain.brainstem.vigilance import vigilance_current
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts
from selector_or_gain.tasks.detection import DetectionTask

ROOT = Path(__file__).resolve().parents[2]
AMPLITUDES = (40.0, 50.0, 55.0, 60.0, 70.0, 85.0, 100.0)
INTENSITY = 250.0  # pA on EACH of the two populations of V1
N_TRIALS = 60
SEED = 20261222
AREA = "9/46d"

c = load_connectivity(ROOT / "data/derived/connectivity.npz")
cx = Cortex(
    c.areas,
    c.fln,
    c.sln,
    rescale_spine_count(load_spine_counts(ROOT / "data/raw/spine_counts.csv", c.areas)),
)
task = DetectionTask()
v1, readout = cx.index(task.stimulus_area), cx.index(AREA)


def measure(single_trial_constant, intensity):
    """single_trial_constant: (2, 1, areas). Rest is computed on one trial, then
    `repeat` gives each trial its own noise."""
    stim = single_trial_constant.copy()
    stim[0, 0, v1] += intensity
    stim[1, 0, v1] += intensity
    state = cx.rest(single_trial_constant, duration=3.0, dt=task.dt).repeat(N_TRIALS)
    rng = np.random.default_rng(SEED)
    onset = round(task.baseline / task.dt)
    offset = onset + round(task.stimulus_duration / task.dt)
    end = onset + round(task.after_onset / task.dt)
    start = end - round(task.hit_window / task.dt)
    total = np.zeros((2, N_TRIALS))
    count = 0
    for i in range(end):
        state = cx.step(
            state, stim if onset <= i < offset else single_trial_constant, task.dt, rng
        )
        if i >= start:
            total += state.r_e[:, :, readout]
            count += 1
    r = total / count
    return {
        "ignition": float(((r[0] + r[1]) > task.hit_threshold).mean()),
        "r1": float(r[0].mean()),
        "r2": float(r[1].mean()),
        "wins1": float((r[0] > r[1]).mean()),
    }


print(f"{N_TRIALS} trials, seed {SEED}, stimulus {INTENSITY:.0f} pA per population")
print(f"readout area {AREA}, ignition threshold {task.hit_threshold:.0f} Hz\n")
print(
    f"{'model':>7} {'ampl':>6} {'no stim':>10} {'with stim':>10} "
    f"{'r_pop1':>8} {'r_pop2':>8} {'pop1 wins':>11}"
)
for name in ("A", "B"):
    for amplitude in AMPLITUDES:
        if name == "A":
            k = selection_current(c.hierarchy, amplitude, 0)[:, None, :]
        else:
            k = np.stack([vigilance_current(c.hierarchy, amplitude)] * 2)[:, None, :]
        without = measure(k, 0.0)
        with_stimulus = measure(k, INTENSITY)
        print(
            f"{name:>7} {amplitude:>6.0f} {without['ignition']:>10.0%} "
            f"{with_stimulus['ignition']:>10.0%} {with_stimulus['r1']:>8.3f} "
            f"{with_stimulus['r2']:>8.3f} {with_stimulus['wins1']:>11.0%}"
        )
    print()
