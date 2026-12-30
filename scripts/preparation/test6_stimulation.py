"""Test 6: response to a brief cortical stimulation, awake and under
anaesthesia, in the two models.

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: a table on standard output.
Assumption: 20 ms pulse on both populations of one area. A awake: closed loop,
            marking 60 pA. A under anaesthesia: switch off, hence no marking,
            cortex unchanged (decision 14). B awake: vigilance 60 pA. B under
            anaesthesia: same vigilance, GABA_A conductances multiplied
            (decision 21). Early response: 0 to 100 ms after pulse onset, in
            the stimulated area. Late response: 200 to 500 ms, number of
            unstimulated areas above 5 Hz.

Usage: python scripts/preparation/test6_stimulation.py [seed]
"""

import sys

import numpy as np
from _common import AMPLITUDE, DT, IGNITION, load

from selector_or_gain.brainstem.loop import model_a_current
from selector_or_gain.brainstem.selector import CompetitiveSelector

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261227
TRIALS = 50
BEFORE, PULSE, TOTAL = 0.1, 0.02, 0.7
LATE_THRESHOLD = 5.0
AREAS = ("V1", "F1")
INTENSITIES = (500.0, 2000.0)
ANAESTHESIA_GABA = (1.2, 1.5)


def main() -> None:
    c, cortex, gain = load()
    n = len(c.areas)
    sel = CompetitiveSelector()
    conditions = [
        ("A awake", 1.0, False, True),
        ("A anaesthesia", 1.0, False, False),
        ("B awake", 1.0, True, False),
    ]
    conditions += [(f"B GABA x{f}", f, True, False) for f in ANAESTHESIA_GABA]
    steps, t0 = round(TOTAL / DT), round(BEFORE / DT)
    t1 = round((BEFORE + PULSE) / DT)
    early_window = (t0, t0 + round(0.1 / DT))
    late_window = (t0 + round(0.2 / DT), t0 + round(0.5 / DT))
    print(f"{TRIALS} trials, seed {SEED}, pulse of {1000 * PULSE:.0f} ms")
    print(
        " area | intensity | condition     | early stimulated area (Hz) |"
        " late areas > 5 Hz     | late 9/46d (Hz)   | ignited trials"
    )
    for area in AREAS:
        for intensity in INTENSITIES:
            for name, factor, vigilance, loop in conditions:
                cx = cortex(factor)
                background = gain if vigilance else np.zeros((2, 1, n))
                state = cx.rest(background, duration=3.0).repeat(TRIALS)
                rng = np.random.default_rng(SEED)
                i, pf = cx.index(area), cx.index("9/46d")
                early, late = np.zeros(TRIALS), np.zeros((TRIALS, n))
                for k in range(steps):
                    ext = np.zeros((2, TRIALS, n)) + background
                    if t0 <= k < t1:
                        ext[:, :, i] += intensity
                    if loop:
                        ie, _ = cx.currents(state, ext)
                        ext = ext + model_a_current(ie, c.hierarchy, sel, AMPLITUDE)
                    state = cx.step(state, ext, DT, rng)
                    if early_window[0] <= k < early_window[1]:
                        early += state.r_e[:, :, i].max(axis=0)
                    if late_window[0] <= k < late_window[1]:
                        late += state.r_e.max(axis=0)
                early /= early_window[1] - early_window[0]
                late /= late_window[1] - late_window[0]
                others = np.delete(late.mean(axis=0), i)
                print(
                    f" {area:4} | {intensity:9.0f} | {name:13} |"
                    f" {early.mean():26.2f} |"
                    f" {int((others > LATE_THRESHOLD).sum()):21d} |"
                    f" {late[:, pf].mean():17.2f} |"
                    f" {np.mean(late[:, pf] > IGNITION):.2f}",
                    flush=True,
                )


if __name__ == "__main__":
    main()
