"""Test 2: does a vigilance gain that fluctuates from one trial to the next
(variant of B) make a separation between detected and missed trials appear in
the brainstem, and does removing the baseline suppress it without suppressing
that of model A?

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: a table on standard output.
Assumption: single stimulus of BACKGROUND pA on one stream, the other stream at
            zero, as in the form retained for tests 1 and 2 (trial detected or
            missed). Model B: vigilance amplitude drawn per trial from a normal
            distribution (mean AMPLITUDE, standard deviation SIGMA), constant
            during the trial; the signal of the brainstem is this amplitude.
            Model A: closed loop, signal of the brainstem = rate of the
            selector for the strong stream. Baseline: mean over BASELINE
            seconds before the stimulus. The fluctuating gain is not a model of
            the repository: robustness exploration, declared as such.

Usage: python scripts/preparation/test2_gain_fluctuant.py [seed] [background]
       [sigma ...]
"""

import sys

import numpy as np
from _common import AMPLITUDE, DT, IGNITION, load

from selector_or_gain.brainstem.ascending import stream_strength
from selector_or_gain.brainstem.loop import model_a_current
from selector_or_gain.brainstem.selector import CompetitiveSelector
from selector_or_gain.brainstem.vigilance import vigilance_current

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261227
BACKGROUND = float(sys.argv[2]) if len(sys.argv) > 2 else 122.0
SIGMAS = [float(x) for x in sys.argv[3:]] or [1.0, 3.0, 10.0]
TRIALS = 200
ONSET, END = 0.6, 1.6  # s; the stimulus lasts 1 s as in ordre_temporel
BASELINE = 0.2  # s of baseline before the stimulus
RECORD_EVERY = 10  # one point every 5 ms
INSTANTS = (0.05, 0.1, 0.125, 0.2, 0.5)
MIN_GROUP = 10


def auc(x: np.ndarray, y: np.ndarray) -> float:
    d = x[:, None] - y[None, :]
    return float((d > 0).mean() + 0.5 * (d == 0).mean())


def simulate(model: str, sigma: float, rng: np.random.Generator):
    c, cortex, _ = load()
    cx = cortex()
    n = len(c.areas)
    v1, pf = cx.index("V1"), cx.index("9/46d")
    profile = vigilance_current(c.hierarchy, 1.0)
    assert np.allclose(vigilance_current(c.hierarchy, AMPLITUDE), AMPLITUDE * profile)
    sel = CompetitiveSelector()
    if model == "B":
        amplitude = rng.normal(AMPLITUDE, sigma, TRIALS)
        gain = np.repeat((amplitude[:, None] * profile[None, :])[None], 2, axis=0)
        rest = np.repeat((AMPLITUDE * profile)[None, None, :], 2, axis=0)
    else:
        amplitude = None
        gain = np.zeros((2, TRIALS, n))
        rest = np.zeros((2, 1, n))
    state = cx.rest(rest, duration=3.0).repeat(TRIALS)
    times, brainstem, sensory, frontal = [], [], [], []
    for k in range(round(END / DT)):
        ext = gain.copy()
        if k >= round(ONSET / DT):
            ext[1, :, v1] += BACKGROUND
        if model == "A":
            ie, _ = cx.currents(state, ext)
            ext = ext + model_a_current(ie, c.hierarchy, sel, AMPLITUDE)
        if k % RECORD_EVERY == 0:
            times.append(k * DT - ONSET)
            if model == "A":
                brainstem.append(sel.rates(stream_strength(ie, c.hierarchy).T)[:, 1])
            else:
                brainstem.append(amplitude.copy())
            sensory.append(state.r_e[1, :, v1].copy())
            frontal.append(state.r_e[1, :, pf].copy())
        state = cx.step(state, ext, DT, rng)
    return np.array(times), {
        "brainstem": np.array(brainstem),
        "V1": np.array(sensory),
        "9/46d": np.array(frontal),
    }


def report(title: str, times: np.ndarray, signals: dict) -> None:
    detected = signals["9/46d"][-20:].mean(axis=0) > IGNITION
    print(f"{title}: detected {detected.sum()}, missed {(~detected).sum()}")
    if min(detected.sum(), (~detected).sum()) < MIN_GROUP:
        print("   too few trials in one group for an AUC")
        return
    before = (times >= -BASELINE) & (times < 0)
    for name, x in signals.items():
        # rounding: a constant signal must give an exactly zero difference, not
        # a residue
        baseline = x[before].mean(axis=0)
        x = np.round(x, 9)
        baseline = np.round(baseline, 9)
        row = [f"baseline {auc(baseline[detected], baseline[~detected]):.3f}"]
        for t in INSTANTS:
            j = int(np.argmin(np.abs(times - t)))
            raw = auc(x[j, detected], x[j, ~detected])
            net = auc((x[j] - baseline)[detected], (x[j] - baseline)[~detected])
            row.append(f"{1000 * t:.0f} ms raw {raw:.3f} net {net:.3f}")
        print(f"   {name:9} AUC: " + " | ".join(row))


def main() -> None:
    print(f"seed {SEED}, {TRIALS} trials, single stimulus {BACKGROUND:g} pA")
    times, signals = simulate("A", 0.0, np.random.default_rng(SEED))
    report("model A", times, signals)
    for sigma in SIGMAS:
        times, signals = simulate("B", sigma, np.random.default_rng(SEED))
        report(f"model B, gain {AMPLITUDE:.0f} +/- {sigma:g} pA", times, signals)


if __name__ == "__main__":
    main()
