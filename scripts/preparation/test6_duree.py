"""Test 6, analysis of the failure of A: is the late response missing because
the pulse is brief?

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: a table on standard output.
Assumption: pulse on both populations of V1, of variable duration. Late
            response read from 200 to 500 ms after the END of the pulse (and
            not after its onset, so that the durations are comparable). A
            awake: closed loop, marking 60 pA, no vigilance. B awake: vigilance
            60 pA. Variant, sleep branch: no marking, GABA_A multiplied. The
            maximal marking received during the trial is also recorded, to know
            whether the selector engaged.

Usage: python scripts/preparation/test6_duree.py [seed]
"""

import sys

import numpy as np
from _common import AMPLITUDE, DT, IGNITION, load

from selector_or_gain.brainstem.loop import model_a_current
from selector_or_gain.brainstem.selector import CompetitiveSelector

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261227
TRIALS = 50
BEFORE = 0.1
DURATIONS = (0.02, 0.05, 0.1, 0.2, 0.5)
INTENSITIES = (500.0, 2000.0)
LATE_THRESHOLD = 5.0
SLEEP_FACTORS = (1.2, 1.5)


def main() -> None:
    c, cortex, gain = load()
    n = len(c.areas)
    sel = CompetitiveSelector()
    conditions = [
        ("A awake", 1.0, False, True, DURATIONS),
        ("B awake", 1.0, True, False, DURATIONS),
    ]
    conditions += [
        (f"A-prime sleep x{f}", f, False, False, DURATIONS[:1]) for f in SLEEP_FACTORS
    ]
    print(
        f"{TRIALS} trials, seed {SEED}, pulse on V1; "
        "late = 200 to 500 ms after the end of the pulse"
    )
    print(
        " condition            | intensity | pulse (ms) | late areas > 5 Hz     |"
        " late 9/46d (Hz)   | ignited trials  | maximal marking (pA)"
    )
    for name, factor, vigilance, loop, durations in conditions:
        cx = cortex(factor)
        background = gain if vigilance else np.zeros((2, 1, n))
        i, pf = cx.index("V1"), cx.index("9/46d")
        for intensity in INTENSITIES:
            for duration in durations:
                state = cx.rest(background, duration=3.0).repeat(TRIALS)
                rng = np.random.default_rng(SEED)
                t0, t1 = round(BEFORE / DT), round((BEFORE + duration) / DT)
                late_window = (t1 + round(0.2 / DT), t1 + round(0.5 / DT))
                late, marking = np.zeros((TRIALS, n)), 0.0
                for k in range(late_window[1]):
                    ext = np.zeros((2, TRIALS, n)) + background
                    if t0 <= k < t1:
                        ext[:, :, i] += intensity
                    if loop:
                        ie, _ = cx.currents(state, ext)
                        m = model_a_current(ie, c.hierarchy, sel, AMPLITUDE)
                        marking = max(marking, float(np.max(m)))
                        ext = ext + m
                    state = cx.step(state, ext, DT, rng)
                    if late_window[0] <= k < late_window[1]:
                        late += state.r_e.max(axis=0)
                late /= late_window[1] - late_window[0]
                others = np.delete(late.mean(axis=0), i)
                print(
                    f" {name:20} | {intensity:9.0f} | {1000 * duration:10.0f} |"
                    f" {int((others > LATE_THRESHOLD).sum()):21d} |"
                    f" {late[:, pf].mean():17.2f} |"
                    f" {np.mean(late[:, pf] > IGNITION):15.2f} | {marking:.1f}",
                    flush=True,
                )


if __name__ == "__main__":
    main()
