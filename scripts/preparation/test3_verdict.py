"""Test 3: application of the frozen rule (commit 360b2c8) to the values read on
Figure 4C of Minert and Devor (2016).

Consumes: the values printed by test3_numerisation_fig4c.py, copied below.
Produces: a table on standard output.
Assumption: form 3 then 2 of the rule (values read on a figure, two groups,
            mean, standard deviation = SEM * square root of n, group size).
            LORR dose, pentobarbital, bilateral lesion against control.
            Positive = model A. Level 98.75%. Sensitivity to the reading: SEM
            multiplied by INFLATIONS, means shifted by SHIFT mg/kg in the
            unfavourable direction.

Usage: python scripts/preparation/test3_verdict.py
"""

import numpy as np

from selector_or_gain.analysis.verdict import direction_verdict_groups

# mean, SEM, n
CONTROL = (19.5, 0.9, 35)
BILATERAL = (30.3, 2.4, 17)
PARTIAL = (23.4, 1.9, 12)  # reported without a verdict
INFLATIONS = (1.0, 2.0, 3.0)
SHIFT = 1.0


def read(lesioned, intact, inflation=1.0, shift=0.0):
    sd = (
        lesioned[1] * inflation * np.sqrt(lesioned[2]),
        intact[1] * inflation * np.sqrt(intact[2]),
    )
    return direction_verdict_groups(
        (lesioned[0] - shift, intact[0] + shift), sd, (lesioned[2], intact[2])
    )


def main() -> None:
    for g in INFLATIONS:
        for d in (0.0, SHIFT):
            v = read(BILATERAL, CONTROL, g, d)
            low, high = v.intervals["difference"]
            print(
                f"bilateral - control, SEM x{g:g}, shift {d:g}: "
                f"[{low:.1f}, {high:.1f}] mg/kg -> {v.label}"
            )
    v = read(PARTIAL, CONTROL)
    low, high = v.intervals["difference"]
    print(
        f"partial - control (no verdict of record): "
        f"[{low:.1f}, {high:.1f}] mg/kg -> {v.label}"
    )
    print(f"dose ratio, bilateral / control: {BILATERAL[0] / CONTROL[0]:.2f}")


if __name__ == "__main__":
    main()
