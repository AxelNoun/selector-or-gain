"""Test 3: frozen rule applied to Figure 4C of Minert and Devor (2016).

Consumes: the values below, read once by digitisation from the accepted
          manuscript (doi:10.1016/j.expneurol.2015.10.001), Figure 4C, dark
          bars: pentobarbital dose at loss of the righting reflex, mean and
          standard error, group size printed under each bar.
Produces: the interval and the verdict on standard output.
Assumption: form 3 then 2 of the frozen rule. The embedded image has 0.24
            mg/kg per pixel. The verdict is recomputed with both means moved
            against the sign found and both standard errors enlarged, by one
            pixel and by four.

Usage: python scripts/test3_minert_devor.py
"""

import numpy as np

from selector_or_gain.analysis.verdict import direction_verdict_groups

# mean (mg/kg), standard error, animals
CONTROL = (19.5, 0.9, 35)
BILATERAL = (30.3, 2.4, 17)
PARTIAL = (23.4, 1.9, 12)
PIXEL = 0.24  # mg/kg


def read(lesioned, intact, shift=0.0):
    sd = tuple((g[1] + shift) * np.sqrt(g[2]) for g in (lesioned, intact))
    means = (lesioned[0] - shift, intact[0] + shift)
    return direction_verdict_groups(means, sd, (lesioned[2], intact[2]))


def main() -> None:
    cases = (
        ("bilateral lesion minus control", BILATERAL, 0.0),
        ("same, every reading off by one pixel", BILATERAL, PIXEL),
        ("same, every reading off by four pixels", BILATERAL, 4 * PIXEL),
        ("partial lesion minus control, no verdict of record", PARTIAL, 0.0),
    )
    for name, group, shift in cases:
        v = read(group, CONTROL, shift)
        low, high = v.intervals["difference"]
        print(f"{name}: [{low:.1f}, {high:.1f}] mg/kg, {v.label}")
    print(f"dose ratio, bilateral over control: {BILATERAL[0] / CONTROL[0]:.2f}")


if __name__ == "__main__":
    main()
