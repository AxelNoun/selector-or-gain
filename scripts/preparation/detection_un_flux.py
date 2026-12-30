"""Detection curve of the model for a single stream, to be compared with the
published psychometric curves (IBL 2021, Steinmetz 2019).

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: a table on standard output.
Assumption: same protocol as fenetre_bruit.py (sustained stimulus on V1 from
            100 ms to 1.1 s, readout in 9/46d over the last 300 ms, ignition
            above 15 Hz), but a single stream is stimulated, cortex alone,
            without brainstem. No experimental data is opened.

Usage: python scripts/preparation/detection_un_flux.py [seed] [currents]
       Currents in pA separated by commas.
"""

import sys
from pathlib import Path

import numpy as np

from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts

ROOT = Path(__file__).resolve().parents[2]
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261227
TRIALS = 100
DT = 0.0005
ONSET, END = 0.1, 1.1
READOUT = 0.3
IGNITION = 15.0
CURRENTS = (
    tuple(float(x) for x in sys.argv[2].split(","))
    if len(sys.argv) > 2
    else (0.0, 100.0, 120.0, 130.0, 135.0, 140.0, 145.0, 150.0, 160.0, 180.0, 250.0)
)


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
    print(f"single stream, cortex only, {TRIALS} trials, seed {SEED}")
    print(
        " current (pA) | ignited trials | mean rate stimulated stream (Hz) |"
        " unstimulated stream (Hz)"
    )
    for current in CURRENTS:
        rng = np.random.default_rng(SEED)
        state = rest.repeat(TRIALS)
        total = np.zeros((2, TRIALS))
        for k in range(steps):
            ext = np.zeros((2, TRIALS, n))
            if k >= onset:
                ext[0, :, v1] += current
            state = cx.step(state, ext, DT, rng)
            if k >= readout:
                total += state.r_e[:, :, readout_area]
        r = total / (steps - readout)
        print(
            f" {current:12.0f} | {np.mean(r[0] > IGNITION):15.2f} |"
            f" {r[0].mean():28.2f} | {r[1].mean():8.2f}",
            flush=True,
        )


if __name__ == "__main__":
    main()
