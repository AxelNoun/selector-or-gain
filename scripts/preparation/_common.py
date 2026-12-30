"""Loading shared by the scripts of tests 4 to 7 (no experimental data).

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
"""

from pathlib import Path

import numpy as np

from selector_or_gain.brainstem.vigilance import vigilance_current, vigilance_gaba
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.parameters import Parameters
from selector_or_gain.cortex.spines import load_spine_counts

ROOT = Path(__file__).resolve().parents[2]
DT = 0.0005
AMPLITUDE = 60.0  # pA, vigilance of B and marking of A
IGNITION = 15.0  # Hz


def load():
    c = load_connectivity(ROOT / "data/derived/connectivity.npz")
    chi = rescale_spine_count(
        load_spine_counts(ROOT / "data/raw/spine_counts.csv", c.areas)
    )

    def cortex(factor: float = 1.0) -> Cortex:
        return Cortex(c.areas, c.fln, c.sln, chi, vigilance_gaba(Parameters(), factor))

    gain = np.repeat(
        vigilance_current(c.hierarchy, AMPLITUDE)[None, None, :], 2, axis=0
    )
    return c, cortex, gain
