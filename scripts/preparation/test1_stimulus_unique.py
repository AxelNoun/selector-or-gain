"""Test 1, single-stimulus form: in model A, does the signal of the brainstem
carry the side of the stimulus, including on missed trials?

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: a table on standard output.
Assumption: model A in closed loop, amplitude 60 pA. A single stream receives
            the stimulus (the second), the other receives the base. Early
            window: 100 to 300 ms after the onset of the stimulus; late window:
            700 to 1000 ms. The side is said to be carried by a signal when,
            on the trial, its mean is higher for the stimulated stream than for
            the other. In model B the signal of the brainstem is a constant
            common to both streams: it carries no side by construction (0.5).

Usage: python scripts/preparation/test1_stimulus_unique.py [seed]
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
TRIALS = 100
DT = 0.0005
ONSET, END = 0.1, 1.1
EARLY = (0.1, 0.3)  # s after the onset of the stimulus
LATE = (0.7, 1.0)
AMPLITUDE = 60.0
IGNITION = 15.0
# (base, supplement of the stimulated stream) in pA: threshold of the model
# without base, then two affine maps of decision 26 at the contrast of 25 %.
CONDITIONS = (
    (0.0, 118.0),
    (0.0, 122.0),
    (0.0, 125.0),
    (0.0, 250.0),
    (130.0, 4.9),
    (135.0, 2.9),
)


def share(x: np.ndarray, mask: np.ndarray) -> str:
    """Share of the trials of the mask in which the stimulated stream (index 1) wins."""
    if mask.sum() == 0:
        return " n/a "
    return f"{np.mean(x[1, mask] > x[0, mask]):5.2f}"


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
    rest = cx.rest(np.zeros((2, 1, n)), duration=3.0)
    steps, onset = round(END / DT), round(ONSET / DT)
    window = {
        k: (onset + round(a / DT), onset + round(b / DT))
        for k, (a, b) in (("e", EARLY), ("l", LATE))
    }
    print(
        f"model A, closed loop, {TRIALS} trials, seed {SEED},"
        f" amplitude {AMPLITUDE:.0f} pA"
    )
    print(
        " base | suppl. | detected | side carried, early window: brainstem det/miss"
        " | V1 det/miss | 9/46d det/miss | early marking stimulated/other (pA)"
    )
    for base, supplement in CONDITIONS:
        rng = np.random.default_rng(SEED)
        state = rest.repeat(TRIALS)
        brainstem, sensory, frontal, marking = (np.zeros((2, TRIALS)) for _ in range(4))
        late = np.zeros((2, TRIALS))
        for k in range(steps):
            ext = np.zeros((2, TRIALS, n))
            if k >= onset:
                ext[0, :, v1] += base
                ext[1, :, v1] += base + supplement
            ie, _ = cx.currents(state, ext)
            m = model_a_current(ie, c.hierarchy, sel, AMPLITUDE)
            if window["e"][0] <= k < window["e"][1]:
                brainstem += sel.rates(stream_strength(ie, c.hierarchy).T).T
                sensory += state.r_e[:, :, v1]
                frontal += state.r_e[:, :, pf]
                marking += m.max(axis=2)
            state = cx.step(state, ext + m, DT, rng)
            if window["l"][0] <= k < window["l"][1]:
                late += state.r_e[:, :, pf]
        det = (late / (window["l"][1] - window["l"][0])).max(axis=0) > IGNITION
        marking /= window["e"][1] - window["e"][0]
        print(
            f" {base:4.0f} | {supplement:6.1f} | {det.mean():8.2f} |"
            f" {share(brainstem, det)} / {share(brainstem, ~det)} |"
            f" {share(sensory, det)} / {share(sensory, ~det)} |"
            f" {share(frontal, det)} / {share(frontal, ~det)} |"
            f" {marking[1].mean():5.1f} / {marking[0].mean():5.1f}",
            flush=True,
        )


if __name__ == "__main__":
    main()
