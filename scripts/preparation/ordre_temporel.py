"""Test 2: in model A, does the separation between detected and missed trials
appear in the brainstem before the frontal ignition?

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: a table on standard output.
Assumption: model A in closed loop, 135 pA on both streams and 1 pA of
            supplement on the second, the point at which about half of the
            trials ignite (fenetre_bruit). A trial is detected if the rate in
            9/46d exceeds 15 Hz at the end of the trial. At every instant, the
            area under the ROC curve (AUC) between detected and missed trials
            is computed for three signals: output rate of the selector (strong
            stream), rate of V1 (strong stream), rate of 9/46d (strong stream).
            The separation time is the first instant at which the AUC exceeds
            AUC_THRESHOLD and stays above it for 50 ms.

Usage: python scripts/preparation/ordre_temporel.py [seed]
"""

import sys
from pathlib import Path

import numpy as np

from selector_or_gain.brainstem.ascending import stream_strength
from selector_or_gain.brainstem.loop import model_a_current
from selector_or_gain.brainstem.selector import CompetitiveSelector
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts

ROOT = Path(__file__).resolve().parents[2]
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261227
TRIALS = 200
DT = 0.0005
ONSET, END = 0.1, 1.1
AMPLITUDE = 60.0
BACKGROUND, GAP = 135.0, 1.0
IGNITION = 15.0
RECORD_EVERY = 10  # one point every 5 ms
AUC_THRESHOLD = 0.75
HOLD = 10  # points, that is 50 ms


def auc(x: np.ndarray, y: np.ndarray) -> float:
    """Probability that a value of x exceeds a value of y (ties count 1/2)."""
    d = x[:, None] - y[None, :]
    return float((d > 0).mean() + 0.5 * (d == 0).mean())


def first_hold(values: np.ndarray) -> int | None:
    ok = values > AUC_THRESHOLD
    for i in range(len(ok) - HOLD):
        if ok[i : i + HOLD].all():
            return i
    return None


def main() -> None:
    c = load_connectivity(ROOT / "data/derived/connectivity.npz")
    cx = Cortex(
        c.areas,
        c.fln,
        c.sln,
        rescale_spine_count(
            load_spine_counts(ROOT / "data/raw/spine_counts.csv", c.areas)
        ),
    )
    n = len(c.areas)
    v1, pf = cx.index("V1"), cx.index("9/46d")
    sel = CompetitiveSelector()
    rng = np.random.default_rng(SEED)
    state = cx.rest(np.zeros((2, 1, n)), duration=3.0).repeat(TRIALS)
    steps, onset = round(END / DT), round(ONSET / DT)
    times, brainstem, sensory, frontal = [], [], [], []
    for k in range(steps):
        ext = np.zeros((2, TRIALS, n))
        if k >= onset:
            ext[0, :, v1] += BACKGROUND
            ext[1, :, v1] += BACKGROUND + GAP
        ie, _ = cx.currents(state, ext)
        ext = ext + model_a_current(ie, c.hierarchy, sel, AMPLITUDE)
        if k % RECORD_EVERY == 0:
            strength = stream_strength(ie, c.hierarchy).T  # (trials, 2)
            times.append(k * DT - ONSET)
            brainstem.append(sel.rates(strength)[:, 1])
            sensory.append(state.r_e[1, :, v1].copy())
            frontal.append(state.r_e[1, :, pf].copy())
        state = cx.step(state, ext, DT, rng)
    times = np.array(times)
    signals = {
        "brainstem selector": np.array(brainstem),
        "V1": np.array(sensory),
        "9/46d": np.array(frontal),
    }
    detected = signals["9/46d"][-20:].mean(axis=0) > IGNITION
    print(
        f"seed {SEED}, {TRIALS} trials, {BACKGROUND:.0f} pA + {GAP:.0f} pA,"
        f" amplitude {AMPLITUDE:.0f} pA"
    )
    print(f"detected trials: {detected.sum()}; missed: {(~detected).sum()}")
    if detected.sum() < 10 or (~detected).sum() < 10:
        print("too few trials in one group for an AUC")
        return
    for name, x in signals.items():
        curve = np.array(
            [auc(x[i, detected], x[i, ~detected]) for i in range(len(times))]
        )
        i = first_hold(curve)
        instant = (
            "never"
            if i is None
            else f"{1000 * times[i]:7.1f} ms after the onset of the stimulus"
        )
        print(f"  {name:18} : AUC > {AUC_THRESHOLD} held from {instant}")
        for t in (0.05, 0.1, 0.2, 0.3, 0.5):
            j = int(np.argmin(np.abs(times - t)))
            print(f"      AUC at {1000 * t:4.0f} ms: {curve[j]:.3f}")


if __name__ == "__main__":
    main()
