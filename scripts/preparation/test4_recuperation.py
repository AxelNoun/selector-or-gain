"""Test 4: in which order do the areas recover their response when the
anaesthesia lifts?

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: a table on standard output.
Assumption: model B: GABA_A factor decreasing from 1.60 to 1.00; at each value
            the cortex starts from rest, receives 250 pA on one stream of V1
            for 1 s, vigilance 60 pA, mean of 20 trials with the noise of the
            model. An area has recovered its response at the largest factor at
            which its rate reaches half of its awake rate (areas above 5 Hz
            when awake). Model A: the switch turns back on at once; the cortex
            with and without marking is compared, area by area.

Usage: python scripts/preparation/test4_recuperation.py [seed]
"""

import sys

import numpy as np
from _common import AMPLITUDE, DT, load
from scipy.stats import spearmanr

from selector_or_gain.brainstem.loop import model_a_current
from selector_or_gain.brainstem.selector import CompetitiveSelector

STIMULUS = 250.0
FACTORS = np.round(np.arange(1.60, 0.999, -0.02), 2)
AWAKE_THRESHOLD = 5.0
TRIALS = 20
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261227


def response(cx, background, c, n, loop=False, stimulus=STIMULUS):
    sel = CompetitiveSelector()
    rng = np.random.default_rng(SEED)
    state = cx.rest(background, duration=3.0).repeat(TRIALS)
    steps, readout = round(1.0 / DT), round(0.3 / DT)
    total = np.zeros(n)
    v1 = cx.index("V1")
    for k in range(steps):
        ext = np.zeros((2, TRIALS, n)) + background
        ext[0, :, v1] += stimulus
        if loop:
            ie, _ = cx.currents(state, ext)
            ext = ext + model_a_current(ie, c.hierarchy, sel, AMPLITUDE)
        state = cx.step(state, ext, DT, rng)
        if k >= steps - readout:
            total += state.r_e[0].mean(axis=0)
    return total / readout


def main() -> None:
    c, cortex, gain = load()
    n = len(c.areas)
    rates = {float(f): response(cortex(float(f)), gain, c, n) for f in FACTORS}
    awake = rates[1.0]
    active = awake > AWAKE_THRESHOLD
    recovery = np.full(n, np.nan)
    for i in np.flatnonzero(active):
        ok = [f for f in FACTORS if rates[float(f)][i] >= 0.5 * awake[i]]
        recovery[i] = max(ok)
    print(
        f"MODEL B ({TRIALS} trials, seed {SEED}): {active.sum()} areas above"
        f" {AWAKE_THRESHOLD} Hz when awake"
    )
    for i in np.argsort(c.hierarchy):
        if active[i]:
            print(
                f"  {c.areas[i]:6} hierarchy {c.hierarchy[i]:.2f} |"
                f" awake {awake[i]:6.2f} Hz | recovery at factor {recovery[i]:.2f}"
            )
    r = spearmanr(c.hierarchy[active], recovery[active])
    print(f"distinct values of the recovery factor: {sorted(set(recovery[active]))}")
    print(
        f"Spearman hierarchy / recovery factor: rho = {r.statistic:.3f},"
        f" p = {r.pvalue:.3g}, n = {int(active.sum())}"
    )

    zero = np.zeros((2, 1, n))
    print("\nMODEL A: rate per area with marking (awake) and without (switch off)")
    for stim in (125.0, 250.0):
        a = response(cortex(), zero, c, n, True, stim)
        s = response(cortex(), zero, c, n, False, stim)
        lost = (a > AWAKE_THRESHOLD) & (s < 0.5 * a)
        for i in np.argsort(c.hierarchy):
            if lost[i]:
                print(
                    f"    {c.areas[i]:6} hierarchy {c.hierarchy[i]:.2f}:"
                    f" {a[i]:.2f} Hz with marking, {s[i]:.2f} Hz without"
                )
        print(
            f"  stimulus {stim:.0f} pA: {int((a > AWAKE_THRESHOLD).sum())} areas"
            f" active when awake, {int(lost.sum())} lose more than half without"
            f" marking; maximal difference {np.max(np.abs(a - s)):.2f} Hz"
        )


if __name__ == "__main__":
    main()
