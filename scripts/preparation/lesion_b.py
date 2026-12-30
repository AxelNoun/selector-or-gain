"""Test 3, model B side: what does B predict for a lesion of the brainstem?

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: a table on standard output.
Assumption: in B the brainstem is only an arousal node. A lesion of a fraction f
            removes the same fraction of the vigilance current. The GABAergic
            anaesthetic is the factor on the GABA_A conductances. The required
            dose is the smallest factor at which a 250 pA stimulus no longer
            ignites 9/46d (15 Hz threshold), found by bisection. Noise-free.

Usage: python scripts/preparation/lesion_b.py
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
AMPLITUDE = 60.0
STIMULUS = 250.0
IGNITION = 15.0
LESIONS = (0.0, 0.25, 0.5, 0.75, 1.0)
BOUNDS = (1.0, 2.0)
ITERATIONS = 8


def main() -> None:
    c = load_connectivity(ROOT / "data/derived/connectivity.npz")
    chi = rescale_spine_count(
        load_spine_counts(ROOT / "data/raw/spine_counts.csv", c.areas)
    )

    def ignites(factor: float, amplitude: float) -> bool:
        cx = Cortex(c.areas, c.fln, c.sln, chi, vigilance_gaba(Parameters(), factor))
        ext = np.repeat(
            vigilance_current(c.hierarchy, amplitude)[None, None, :], 2, axis=0
        )
        ext[0, 0, cx.index("V1")] += STIMULUS
        return cx.rest(ext, duration=3.0).r_e[0, 0, cx.index("9/46d")] > IGNITION

    print(
        f"vigilance {AMPLITUDE:.0f} pA, stimulus {STIMULUS:.0f} pA, "
        f"bisection on {BOUNDS}, {ITERATIONS} iterations"
    )
    print(
        " lesion | remaining vigilance | dose (GABA factor) abolishing ignition "
        "| relative to intact"
    )
    reference = None
    for f in LESIONS:
        amplitude = AMPLITUDE * (1.0 - f)
        low, high = BOUNDS
        if not ignites(low, amplitude):
            print(
                f"  {f:5.2f} | {amplitude:6.1f} pA | no ignition even at factor {low}"
            )
            continue
        if ignites(high, amplitude):
            print(f"  {f:5.2f} | {amplitude:6.1f} pA | still ignites at {high}")
            continue
        for _ in range(ITERATIONS):
            middle = (low + high) / 2
            if ignites(middle, amplitude):
                low = middle
            else:
                high = middle
        if reference is None:
            reference = high
        print(
            f"  {f:5.2f} | {amplitude:6.1f} pA | {high:.4f} "
            f"(between {low:.4f} and {high:.4f}) | {100 * high / reference:6.1f} %",
            flush=True,
        )


if __name__ == "__main__":
    main()
