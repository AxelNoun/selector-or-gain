"""Test 5: can a nociceptive input be selected without ignition?

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: a table on standard output.
Assumption: model A, the nociceptive input reaches the selector directly
            (decision 23) and the cortex receives nothing but the marking.
            Model B, the same intensity enters through the somatosensory cortex
            (area 3), vigilance 60 pA; the brainstem is a constant there.
            Sustained stimulus of 1 s, readout over the last 300 ms.

Usage: python scripts/preparation/test5_douleur.py [seed]
"""

import sys

import numpy as np
from _common import AMPLITUDE, DT, IGNITION, load

from selector_or_gain.brainstem.ascending import stream_strength
from selector_or_gain.brainstem.loop import model_a_current
from selector_or_gain.brainstem.selector import CompetitiveSelector

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261227
TRIALS = 50
INTENSITIES = (0.0, 100.0, 150.0, 165.0, 180.0, 200.0, 300.0, 500.0)


def main() -> None:
    c, cortex, gain = load()
    n = len(c.areas)
    cx, sel = cortex(), CompetitiveSelector()
    s1, pf = cx.index("3"), cx.index("9/46d")
    steps, onset, readout = round(1.1 / DT), round(0.1 / DT), round(0.3 / DT)
    print(f"{TRIALS} trials, seed {SEED}")
    print(
        " intensity | A: selector rate (Hz)       | A: marking (pA)   |"
        " A: 9/46d (Hz)  | A: ignited   | B: 9/46d (Hz)  | B: ignited"
    )
    rest_a = cx.rest(np.zeros((2, 1, n)), duration=3.0)
    rest_b = cx.rest(gain, duration=3.0)
    for d in INTENSITIES:
        rng = np.random.default_rng(SEED)
        state = rest_a.repeat(TRIALS)
        direct = np.array([d, 0.0])
        brainstem, marking, fa = np.zeros(TRIALS), np.zeros(TRIALS), np.zeros(TRIALS)
        for k in range(steps):
            ext = np.zeros((2, TRIALS, n))
            ie, _ = cx.currents(state, ext)
            active = direct if k >= onset else None
            m = model_a_current(ie, c.hierarchy, sel, AMPLITUDE, direct=active)
            state = cx.step(state, ext + m, DT, rng)
            if k >= steps - readout:
                strength = stream_strength(ie, c.hierarchy).T
                if active is not None:
                    strength = strength + active
                brainstem += sel.rates(strength)[:, 0]
                marking += m[0].max(axis=1)
                fa += state.r_e[0, :, pf]
        rng = np.random.default_rng(SEED)
        state = rest_b.repeat(TRIALS)
        fb = np.zeros(TRIALS)
        for k in range(steps):
            ext = np.zeros((2, TRIALS, n)) + gain
            if k >= onset:
                ext[0, :, s1] += d
            state = cx.step(state, ext, DT, rng)
            if k >= steps - readout:
                fb += state.r_e[0, :, pf]
        brainstem, marking = brainstem / readout, marking / readout
        fa, fb = fa / readout, fb / readout
        print(
            f" {d:9.0f} | {brainstem.mean():26.2f} | {marking.mean():17.1f} |"
            f" {fa.mean():14.2f} | {np.mean(fa > IGNITION):12.2f} |"
            f" {fb.mean():14.2f} | {np.mean(fb > IGNITION):.2f}",
            flush=True,
        )


if __name__ == "__main__":
    main()
