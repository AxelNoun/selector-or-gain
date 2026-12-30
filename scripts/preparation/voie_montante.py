"""Operating point of the selector once it is connected to the cortex.

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: a table on standard output.
Assumption: open loop. The cortex is brought to its resting state under the
            stimulus alone, the brainstem reads the current of the low-level
            areas, the selector derives the weights from it, and the resulting
            marking is compared with that of the global gain. Noise-free, so that
            the measured difference is exactly that of the models.

Usage: python scripts/preparation/voie_montante.py
"""

from pathlib import Path

import numpy as np

from selector_or_gain.brainstem.ascending import stream_strength
from selector_or_gain.brainstem.selection import marking_current
from selector_or_gain.brainstem.selector import CompetitiveSelector
from selector_or_gain.brainstem.vigilance import vigilance_current
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts

ROOT = Path(__file__).resolve().parents[2]
BACKGROUNDS = (120.0, 130.0, 135.0, 140.0, 250.0)  # pA, including the measured window
AMPLITUDE = 60.0  # pA per population, value of decision 15
GAPS = (0.0, 1.0, 5.0, 20.0)


def main() -> None:
    c = load_connectivity(ROOT / "data/derived/connectivity.npz")
    spines = rescale_spine_count(
        load_spine_counts(ROOT / "data/raw/spine_counts.csv", c.areas)
    )
    cx = Cortex(c.areas, c.fln, c.sln, spines)
    n = len(c.areas)
    v1 = cx.index("V1")
    selector = CompetitiveSelector()

    gain = vigilance_current(c.hierarchy, AMPLITUDE)
    # B is flat across populations by construction: its asymmetry is computed,
    # not assumed, by comparing the two rows of the current it injects.
    current_b = np.repeat(gain[None, :], 2, axis=0)
    asym_b = float(abs(current_b[1].max() - current_b[0].max()))

    print(
        f"amplitude {AMPLITUDE:.0f} pA per population; "
        f"asymmetry of B, computed: {asym_b:.3f}"
    )
    print()
    header = (
        "  background | gap | v stream 1 | v stream 2 | weight 2 | marking 1 "
        "| marking 2 | asym A | cortex decides"
    )
    for background in BACKGROUNDS:
        print(f"background {background:.0f} pA")
        print(header)
        for gap in GAPS:
            ext = np.zeros((2, 1, n))
            ext[0, 0, v1] = background
            ext[1, 0, v1] = background + gap
            state = cx.rest(ext, duration=3.0)
            ie, _ = cx.currents(state, ext)
            v = stream_strength(ie[:, 0, :], c.hierarchy)
            mean = stream_strength(ie[:, 0, :], c.hierarchy, readout="mean")
            decides = "yes" if abs(mean[1] - mean[0]) > 50 else "no"
            if v.max() <= 0.0:
                print(f"  {background:5.0f} | {gap:5.0f} | selector silent")
                continue
            weights = selector.select(v)
            top = marking_current(c.hierarchy, AMPLITUDE, weights).max(axis=1)
            print(
                f"  {background:5.0f} | {gap:5.0f} | {v[0]:8.1f} | {v[1]:8.1f} "
                f"| {weights[1]:7.4f} |"
                f" {top[0]:10.3f} | {top[1]:10.3f} | {abs(top[1] - top[0]):6.3f} "
                f"| {decides}"
            )
        print()


if __name__ == "__main__":
    main()
