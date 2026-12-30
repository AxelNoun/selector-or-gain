"""Fine fit of the multiplicative factor, then comparison of the two curves.

Consumes: data/derived/connectivity.npz and data/raw/spine_counts.csv.
Produces: the multiplicative factor that matches the additive marking at the
          reference intensity, then the two detection curves side by side.
Assumption: the first run (additif_contre_multiplicatif.py) fitted the factor
            too coarsely, the gap at the reference being 11.7%. This script
            narrows the grid so that the comparison of the curves is not one
            between two different operating points.

Output observed on 2026-12-22: factor 1.125, gap 5.0% at the reference; the two
curves agree within 5 points between 200 and 350 pA, less than the binomial
standard deviation of 6.5 points at sixty trials. The two forms are therefore
indistinguishable by this measure, which refutes the argument first given for
decision 12 of the repository.

Usage: python scripts/preparation/additif_contre_multiplicatif_calibrage_fin.py
       Takes about seven minutes. Reuses additif_contre_multiplicatif.py, which
       has to be in the same folder.
"""

import numpy as np
from additif_contre_multiplicatif import AMPLITUDE, REFERENCE, build, measure

from selector_or_gain.brainstem.selection import selection_current
from selector_or_gain.tasks.detection import DetectionTask

FACTORS = (1.120, 1.125, 1.130, 1.135, 1.140, 1.145)
INTENSITIES = (200.0, 250.0, 300.0, 350.0)
N_REFERENCE_TRIALS = 60  # that of additif_contre_multiplicatif.py

task = DetectionTask()
c, additive_cortex = build()
mask = selection_current(c.hierarchy, 1.0, 0)[0]
additive = selection_current(c.hierarchy, AMPLITUDE, 0)[:, None, :]
zero = np.zeros_like(additive)

target = measure(additive_cortex, additive, REFERENCE, task)[0]
print(f"Additive {AMPLITUDE:.0f} pA: {target:.1%} at {REFERENCE:.0f} pA")
print("\nFine fit of the factor:")
best, smallest_gap = None, None
for gain in FACTORS:
    _, cx = build(gain=gain, mask=mask)
    p = measure(cx, zero, REFERENCE, task)[0]
    print(f"  {gain:.3f} -> {p:.1%}")
    if smallest_gap is None or abs(p - target) < smallest_gap:
        best, smallest_gap = gain, abs(p - target)
print(f"\nRetained factor {best:.3f}, gap {smallest_gap:.1%} at the reference\n")

_, multiplicative_cortex = build(gain=best, mask=mask)
print(f"{'intensity':>10} {'additive':>9} {'multiplicative':>14} {'gap':>8}")
a, m = [], []
for x in INTENSITIES:
    pa = measure(additive_cortex, additive, x, task)[0]
    pm = measure(multiplicative_cortex, zero, x, task)[0]
    a.append(pa)
    m.append(pm)
    print(f"{x:>10.0f} {pa:>9.1%} {pm:>14.1%} {pm - pa:>+8.1%}")

a, m = np.array(a), np.array(m)
noise = np.sqrt(0.25 / N_REFERENCE_TRIALS)
print(
    f"\nLargest gap {np.abs(a - m).max():.1%}; binomial standard deviation at "
    f"{N_REFERENCE_TRIALS} trials, around 50%: {noise:.1%}"
)
print(
    "Verdict:",
    "gap within sampling noise"
    if np.abs(a - m).max() < 2 * noise
    else "gap larger than the noise",
)
