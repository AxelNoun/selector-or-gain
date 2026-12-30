"""Conditions of the task of Steinmetz et al. 2019 under an affine contrast to
current map, for the cortex alone, model B and model A.

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: a table on standard output.
Assumption: contrast c maps to base + gain * c on each of the two streams; pairs
            (weak, strong) of the task: 0/25, 25/50, 50/100 and equal contrasts.
            Same protocol and same seed as fenetre_bruit.py. No open data.

Usage: python scripts/preparation/calibration_conditions.py BASE GAIN [seed]
       BASE in pA, GAIN in pA per contrast point.
"""

import sys
from pathlib import Path

import numpy as np

from selector_or_gain.brainstem.ascending import sensory_mask
from selector_or_gain.brainstem.loop import model_a_current
from selector_or_gain.brainstem.selector import CompetitiveSelector
from selector_or_gain.brainstem.vigilance import vigilance_current
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts

ROOT = Path(__file__).resolve().parents[2]
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 20261227
BASE, GAIN = float(sys.argv[1]), float(sys.argv[2])
TRIALS = 100
DT = 0.0005
ONSET, END = 0.1, 1.1  # s, sustained stimulus
READOUT = 0.3  # s, late window that is averaged
AMPLITUDE = 60.0
PAIRS = (
    (0.0, 25.0),
    (25.0, 50.0),
    (50.0, 100.0),
    (25.0, 25.0),
    (50.0, 50.0),
    (100.0, 100.0),
)
IGNITION = 15.0  # Hz, detection threshold of the task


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
    v1, readout_area = cx.index("V1"), cx.index("9/46d")
    read = sensory_mask(c.hierarchy)
    marked = vigilance_current(c.hierarchy, 1.0) > 0
    print(
        f"partition on the actual hierarchy: {read.sum()} read, "
        f"{marked.sum()} marked, overlap {(read & marked).sum()}"
    )
    gain = np.repeat(
        vigilance_current(c.hierarchy, AMPLITUDE)[None, None, :], 2, axis=0
    )
    selector = CompetitiveSelector()
    zero = np.zeros((2, 1, n))
    resting = {
        "cortex only": cx.rest(zero, duration=3.0),
        "B": cx.rest(gain, duration=3.0),
    }
    resting["A"] = resting["cortex only"]  # the brainstem of A is silent at rest
    steps = round(END / DT)
    onset, readout = round(ONSET / DT), steps - round(READOUT / DT)

    print(
        f"{TRIALS} trials, seed {SEED}, amplitude {AMPLITUDE:.0f} pA, readout in 9/46d"
    )
    print(
        " contrasts | background | gap | condition   | strong stream wins | r weak "
        "| r strong | ignited | mean marking weak/strong"
    )
    print(f"map: {BASE:.0f} pA + {GAIN:.3f} pA per contrast point")
    for weak, strong in PAIRS:
        background, gap = BASE + GAIN * weak, GAIN * (strong - weak)
        for name in ("cortex only", "B", "A"):
            rng = np.random.default_rng(SEED)
            state = resting[name].repeat(TRIALS)
            total = np.zeros((2, TRIALS))
            marking = np.zeros(2)
            for k in range(steps):
                ext = np.zeros((2, TRIALS, n))
                if name == "B":
                    ext += gain
                if k >= onset:
                    ext[0, :, v1] += background
                    ext[1, :, v1] += background + gap
                if name == "A":
                    ie, _ = cx.currents(state, ext)
                    m = model_a_current(ie, c.hierarchy, selector, AMPLITUDE)
                    ext = ext + m
                    if k >= readout:
                        marking += m.max(axis=2).mean(axis=1)
                state = cx.step(state, ext, DT, rng)
                if k >= readout:
                    total += state.r_e[:, :, readout_area]
            r = total / (steps - readout)
            marking /= steps - readout
            wins = float(np.mean(r[1] > r[0]))
            ignited = float(np.mean(r.max(axis=0) > IGNITION))
            print(
                f" {weak:3.0f}/{strong:3.0f} % | {background:6.1f} | {gap:5.1f} "
                f"| {name:11} | {wins:15.2f} | {r[0].mean():8.2f} |"
                f" {r[1].mean():6.2f} | {ignited:8.2f} "
                f"| {marking[0]:6.1f} / {marking[1]:6.1f}"
            )
            sys.stdout.flush()


if __name__ == "__main__":
    main()
