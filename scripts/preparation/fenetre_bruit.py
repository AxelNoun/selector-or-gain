"""Does the 120 to 135 pA window hold with the noise of the model and in closed
loop?

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: a table on standard output.
Assumption: both streams receive a sustained stimulus on V1, the second with a
            small supplement. Three conditions on the same cortex and the same
            noise draw: cortex alone, model B (common current), model A in
            closed loop (the brainstem reads the cortical current again at
            every step). Observable: share of trials in which the stronger
            stream wins in area 9/46d, late window.

Usage: python scripts/preparation/fenetre_bruit.py [seed] [amplitude]
       Without argument, the table of 2026-12-27.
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
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261227
TRIALS = 100
DT = 0.0005
ONSET, END = 0.1, 1.1  # s, sustained stimulus
READOUT = 0.3  # s, late window that is averaged
AMPLITUDE = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0  # pA per population
BACKGROUNDS = (120.0, 130.0, 135.0)
GAPS = (0.0, 1.0, 5.0, 20.0) if len(sys.argv) <= 1 else (0.0, 1.0, 5.0)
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
        f"partition on the real hierarchy: {read.sum()} read, "
        f"{marked.sum()} marked, overlap {(read & marked).sum()}"
    )
    gain = np.repeat(
        vigilance_current(c.hierarchy, AMPLITUDE)[None, None, :], 2, axis=0
    )
    selector = CompetitiveSelector()
    zero = np.zeros((2, 1, n))
    rest = {
        "cortex only": cx.rest(zero, duration=3.0),
        "B": cx.rest(gain, duration=3.0),
    }
    rest["A"] = rest["cortex only"]  # the brainstem of A is silent at rest
    steps = round(END / DT)
    onset, readout = round(ONSET / DT), steps - round(READOUT / DT)

    print(
        f"{TRIALS} trials, seed {SEED}, amplitude {AMPLITUDE:.0f} pA, readout in 9/46d"
    )
    print(
        " background | gap | condition   | strong stream wins | r weak | r strong |"
        " ignited | mean marking weak/strong"
    )
    for background in BACKGROUNDS:
        for gap in GAPS:
            for name in ("cortex only", "B", "A"):
                rng = np.random.default_rng(SEED)
                state = rest[name].repeat(TRIALS)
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
                    f" {background:4.0f} | {gap:5.0f} | {name:11} | {wins:15.2f} |"
                    f" {r[0].mean():8.2f} | {r[1].mean():6.2f} | {ignited:8.2f} |"
                    f" {marking[0]:6.1f} / {marking[1]:6.1f}"
                )
                sys.stdout.flush()


if __name__ == "__main__":
    main()
