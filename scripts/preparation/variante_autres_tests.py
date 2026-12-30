"""Variant A-prime on the tests other than test 7 (no data).

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: tables on standard output.
Assumption: the variant differs from A only on the sleep branch of the switch,
            where the GABA_A conductances of the cortex are multiplied by a
            factor (cortex_under_switch). Three checks:
            1. awake: same trajectory as A, bit for bit (tests 1, 2, 5 and the
               awake part of test 6);
            2. test 3: dose (input D_v) at which the response is lost, switch
               intact or lesioned;
            3. test 4: order in which the areas recover their response when the
               switch turns back on (factor set back to 1 and marking restored
               at once).

Usage: python scripts/preparation/variante_autres_tests.py [seed]
"""

import sys

import numpy as np
from _common import AMPLITUDE, DT, IGNITION, ROOT, load
from scipy.stats import spearmanr

from selector_or_gain.brainstem.loop import model_a_current
from selector_or_gain.brainstem.selection import cortex_under_switch
from selector_or_gain.brainstem.selector import CompetitiveSelector
from selector_or_gain.brainstem.switch import MesopontineSwitch
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.parameters import Parameters
from selector_or_gain.cortex.spines import load_spine_counts

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261227
TRIALS = 20
FACTORS = (1.2, 1.5)
LESIONS = (0.0, 0.4, 0.8)
DOSE_STEP = 0.1  # mV
DOSE_MAX = 9.0  # mV
STIMULUS = 250.0  # pA
AWAKE_THRESHOLD = 5.0  # Hz


def simulate(cx, state, c, sel, rng, duration, stimulus, loop, track=False):
    n = len(c.areas)
    v1 = cx.index("V1")
    steps = round(duration / DT)
    trace = np.zeros((steps, n)) if track else None
    for k in range(steps):
        ext = np.zeros((2, TRIALS, n))
        ext[0, :, v1] += stimulus
        if loop:
            ie, _ = cx.currents(state, ext)
            ext = ext + model_a_current(ie, c.hierarchy, sel, AMPLITUDE)
        state = cx.step(state, ext, DT, rng)
        if track:
            trace[k] = state.r_e[0].mean(axis=0)
    return state, trace


def main() -> None:
    c, cortex, _ = load()
    n = len(c.areas)
    sel = CompetitiveSelector()
    zero = np.zeros((2, 1, n))
    print(f"{TRIALS} trials, seed {SEED}")

    # 1. Awake: the variant returns the Parameters object of A, hence the same cortex.
    chi = rescale_spine_count(
        load_spine_counts(ROOT / "data/raw/spine_counts.csv", c.areas)
    )
    p = Parameters()
    assert cortex_under_switch(p, True, 1.5) is p
    ends = []
    for params in (p, cortex_under_switch(Parameters(), True, 1.5)):
        cx = Cortex(c.areas, c.fln, c.sln, chi, params)
        rng = np.random.default_rng(SEED)
        state = cx.rest(zero, duration=3.0).repeat(TRIALS)
        state, _ = simulate(cx, state, c, sel, rng, 0.5, 125.0, True)
        ends.append((state.r_e.copy(), state.r_i.copy()))
    equal = np.array_equal(ends[0][0], ends[1][0]) and np.array_equal(
        ends[0][1], ends[1][1]
    )
    print(
        "1. awake, closed loop, 125 pA, 0.5 s: "
        f"trajectories identical bit for bit = {equal}; "
        f"maximal difference {np.max(np.abs(ends[0][0] - ends[1][0])):.1e} Hz"
    )

    # 2. Test 3: dose at which the response is lost, lesioned switch.
    print(
        "2. test 3: lesion | dose at which the switch turns off (mV) | relative |"
        " share of ignited trials just before, just after (factor 1.2; 1.5)"
    )
    base = None
    doses = np.round(np.arange(1.0, DOSE_MAX + 1e-9, DOSE_STEP), 2)
    for lesion in LESIONS:
        switch = MesopontineSwitch().lesioned(lesion)
        e = switch.settle(float(doses[0]))
        flip = None
        for d in doses[1:]:
            e = switch.settle(float(d), state=e)
            if not bool(np.all(switch.is_awake(e))):
                flip = float(d)
                break
        if flip is None:
            print(f"   {lesion:.0%} | no switch-off up to {DOSE_MAX} mV")
            continue
        base = base or flip
        shares = []
        for f in FACTORS:
            pf = cortex().index("9/46d")
            readout = round(0.3 / DT)
            res = []
            for awake in (True, False):
                cx = cortex(1.0 if awake else f)
                rng = np.random.default_rng(SEED)
                state = cortex().rest(zero, duration=3.0).repeat(TRIALS)
                state, tr = simulate(
                    cx, state, c, sel, rng, 1.0, STIMULUS, awake, track=False
                )
                # Readout over 300 further ms.
                total = np.zeros(TRIALS)
                for _ in range(readout):
                    state, _ = simulate(cx, state, c, sel, rng, DT, STIMULUS, awake)
                    total += state.r_e[0, :, pf]
                res.append(float(np.mean(total / readout > IGNITION)))
            shares.append(res)
        print(
            f"   {lesion:.0%} | {flip:.1f} | {100 * flip / base:.0f} % |"
            f" {shares[0][0]:.2f}, {shares[0][1]:.2f} ;"
            f" {shares[1][0]:.2f}, {shares[1][1]:.2f}"
        )

    # 3. Test 4: order in which the areas return when the switch turns back on.
    for f in FACTORS:
        rng = np.random.default_rng(SEED)
        asleep, awake_cortex = cortex(f), cortex()
        state = asleep.rest(zero, duration=3.0).repeat(TRIALS)
        state, _ = simulate(asleep, state, c, sel, rng, 1.0, STIMULUS, False)
        before = state.r_e[0].mean(axis=0)
        state, trace = simulate(
            awake_cortex, state, c, sel, rng, 1.5, STIMULUS, True, track=True
        )
        final = trace[-round(0.3 / DT) :].mean(axis=0)
        active = (final > AWAKE_THRESHOLD) & (before < 0.5 * final)
        latency = np.full(n, np.nan)
        for i in np.flatnonzero(active):
            latency[i] = 1000 * DT * int(np.argmax(trace[:, i] >= 0.5 * final[i]))
        r = spearmanr(c.hierarchy[active], latency[active])
        print(
            f"3. test 4, factor {f}: {int(active.sum())} areas recover their"
            f" response; half-height latency from {np.nanmin(latency):.1f} to"
            f" {np.nanmax(latency):.1f} ms;"
            f" Spearman hierarchy / latency: rho = {r.statistic:.3f},"
            f" p = {r.pvalue:.3g}, n = {int(active.sum())}"
        )
        order = [i for i in np.argsort(latency) if active[i]]
        print(
            "   first five: "
            + ", ".join(f"{c.areas[i]} {latency[i]:.1f}" for i in order[:5])
            + " | last five: "
            + ", ".join(f"{c.areas[i]} {latency[i]:.1f}" for i in order[-5:])
        )


if __name__ == "__main__":
    main()
