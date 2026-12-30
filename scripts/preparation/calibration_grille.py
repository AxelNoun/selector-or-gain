"""Two-stream detection surface, cortex alone, to fit the affine contrast to
current map on the omissions published by Steinmetz et al. 2019.

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: a table on standard output.
Assumption: in the task of Steinmetz both sides always exist; a contrast c gives
            the current base + gain * c, so a single stimulus is the pair
            (base + gap, base). Same protocol as fenetre_bruit.py. A trial is
            detected if one of the two streams exceeds 15 Hz in 9/46d. No open
            data.

Usage: python scripts/preparation/calibration_grille.py BASE GAPS
       BASE in pA, GAPS in pA separated by commas.
"""

import sys
from pathlib import Path

import numpy as np

from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts

ROOT = Path(__file__).resolve().parents[2]
BASE = float(sys.argv[1])
GAPS = tuple(float(x) for x in sys.argv[2].split(","))
SEED = 20261227
TRIALS = 100
DT = 0.0005
ONSET, END, READOUT = 0.1, 1.1, 0.3
IGNITION = 15.0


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
    rest = cx.rest(np.zeros((2, 1, n)), duration=3.0)
    steps = round(END / DT)
    onset, readout = round(ONSET / DT), steps - round(READOUT / DT)
    print(f"base {BASE:.0f} pA, cortex only, {TRIALS} trials, seed {SEED}")
    print(" base | gap | detected | strong stream wins")
    for gap in GAPS:
        rng = np.random.default_rng(SEED)
        state = rest.repeat(TRIALS)
        total = np.zeros((2, TRIALS))
        for k in range(steps):
            ext = np.zeros((2, TRIALS, n))
            if k >= onset:
                ext[0, :, v1] += BASE
                ext[1, :, v1] += BASE + gap
            state = cx.step(state, ext, DT, rng)
            if k >= readout:
                total += state.r_e[:, :, readout_area]
        r = total / (steps - readout)
        print(
            f" {BASE:4.0f} | {gap:5.1f} | {np.mean(r.max(axis=0) > IGNITION):8.2f} |"
            f" {np.mean(r[1] > r[0]):.2f}",
            flush=True,
        )


if __name__ == "__main__":
    main()
