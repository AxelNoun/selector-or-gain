"""Test 7: loss and return of the response when the dose rises then falls.

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: tables on standard output.
Assumption: model B, the dose is the GABA_A factor, raised in steps then
            lowered, the state of the cortex being kept from one step to the
            next; at each step 1 s without stimulus then 1 s of a 250 pA
            stimulus on one stream of V1, vigilance 60 pA. Model A, the dose is
            the input D_v of the switch (mV), same ramp, state of the switch
            kept; the cortex is then tested with and without marking.

Usage: python scripts/preparation/test7_transition.py [seed]
"""

import sys

import numpy as np
from _common import AMPLITUDE, DT, IGNITION, load

from selector_or_gain.brainstem.loop import model_a_current
from selector_or_gain.brainstem.selector import CompetitiveSelector
from selector_or_gain.brainstem.switch import MesopontineSwitch

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261227
TRIALS = 20
STIMULUS = 250.0
FACTORS = np.round(np.arange(1.0, 1.801, 0.05), 2)
DOSES = np.round(np.arange(1.0, 3.001, 0.1), 2)
STIMULI_A = (122.0, 125.0, 250.0)
TRIALS_A = 100


def main() -> None:
    c, cortex, gain = load()
    n = len(c.areas)
    v1, pf = cortex().index("V1"), cortex().index("9/46d")
    rng = np.random.default_rng(SEED)
    state = cortex().rest(gain, duration=3.0).repeat(TRIALS)
    half, readout = round(1.0 / DT), round(0.3 / DT)
    print(
        f"MODEL B, {TRIALS} trials, seed {SEED}, stimulus {STIMULUS:.0f} pA, "
        "state kept between steps"
    )
    print(" direction | GABA factor  | ignited trials  | 9/46d (Hz)")
    for direction, series in (("up", FACTORS), ("down", FACTORS[::-1][1:])):
        for f in series:
            cx = cortex(float(f))
            total = np.zeros(TRIALS)
            for k in range(2 * half):
                ext = np.zeros((2, TRIALS, n)) + gain
                if k >= half:
                    ext[0, :, v1] += STIMULUS
                state = cx.step(state, ext, DT, rng)
                if k >= 2 * half - readout:
                    total += state.r_e[0, :, pf]
            r = total / readout
            print(
                f" {direction:8} | {f:12.2f} | {np.mean(r > IGNITION):15.2f} |"
                f" {r.mean():.2f}",
                flush=True,
            )

    switch = MesopontineSwitch()
    print(f"\nMODEL A, switch: bistable window {switch.bistability_window()}")
    print(" direction | dose D_v (mV) | awake")
    e = switch.settle(float(DOSES[0]))
    for direction, series in (("up", DOSES), ("down", DOSES[::-1][1:])):
        for d in series:
            e = switch.settle(float(d), state=e)
            print(f" {direction:8} | {d:13.2f} | {bool(np.all(switch.is_awake(e)))}")

    print(
        "\nMODEL A, cortex with marking (awake) and without (switch off), "
        f"{TRIALS_A} trials"
    )
    print(
        " stimulus (pA) | ignited awake  | ignited anaesthesia |"
        " 9/46d awake / anaesthesia (Hz)"
    )
    cx, sel = cortex(), CompetitiveSelector()
    rest = cx.rest(np.zeros((2, 1, n)), duration=3.0)
    steps, onset = round(1.1 / DT), round(0.1 / DT)
    for stim in STIMULI_A:
        res = []
        for loop in (True, False):
            rng = np.random.default_rng(SEED)
            state = rest.repeat(TRIALS_A)
            total = np.zeros(TRIALS_A)
            for k in range(steps):
                ext = np.zeros((2, TRIALS_A, n))
                if k >= onset:
                    ext[0, :, v1] += stim
                if loop:
                    ie, _ = cx.currents(state, ext)
                    ext = ext + model_a_current(ie, c.hierarchy, sel, AMPLITUDE)
                state = cx.step(state, ext, DT, rng)
                if k >= steps - readout:
                    total += state.r_e[0, :, pf]
            res.append(total / readout)
        print(
            f" {stim:13.0f} | {np.mean(res[0] > IGNITION):14.2f} |"
            f" {np.mean(res[1] > IGNITION):19.2f} |"
            f" {res[0].mean():.2f} / {res[1].mean():.2f}",
            flush=True,
        )


if __name__ == "__main__":
    main()
