"""Test 7, variant A-prime: the sleep branch of the switch inhibits the cortex.
Does the variant show both the loss of the response and the asymmetry?

Consumes: data/derived/connectivity.npz, data/raw/spine_counts.csv
Produces: a table on standard output.
Assumption: the dose is the input D_v of the switch, raised then lowered in
            steps of 0.1 mV, the states of the switch and of the cortex being
            kept. At each step, 1 s without stimulus then 1 s of stimulus on
            one stream of V1. Awake: shared cortex and closed-loop marking.
            Sleep: no marking and GABA_A conductances multiplied by the factor
            (cortex_under_switch). Variant declared after simulation
            (decision 28), before any data.

Usage: python scripts/preparation/test7_variante.py [seed] [comma-separated factors]
"""

import sys

import numpy as np
from _common import AMPLITUDE, DT, IGNITION, load

from selector_or_gain.brainstem.loop import model_a_current
from selector_or_gain.brainstem.selection import cortex_under_switch
from selector_or_gain.brainstem.selector import CompetitiveSelector
from selector_or_gain.brainstem.switch import MesopontineSwitch
from selector_or_gain.cortex.parameters import Parameters

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261227
TRIALS = 20
DOSES = np.round(np.arange(1.0, 3.001, 0.1), 2)
FACTORS = (
    tuple(float(x) for x in sys.argv[2].split(","))
    if len(sys.argv) > 2
    else (1.0, 1.2, 1.5)
)
STIMULI = (125.0, 250.0)


def main() -> None:
    c, cortex, _ = load()
    n = len(c.areas)
    model = cortex()
    v1, pf = model.index("V1"), model.index("9/46d")
    switch, sel = MesopontineSwitch(), CompetitiveSelector()
    half, readout = round(1.0 / DT), round(0.3 / DT)
    print(f"{TRIALS} trials, seed {SEED}; factor 1.0 = model A as specified")
    print(
        " factor  | stimulus | up: last dose with response, first without |"
        " down: last dose without, first with"
    )
    for factor in FACTORS:
        for stimulus in STIMULI:
            rng = np.random.default_rng(SEED)
            state = model.rest(np.zeros((2, 1, n)), duration=3.0).repeat(TRIALS)
            e = switch.settle(float(DOSES[0]))
            record = {}
            for direction, series in (("up", DOSES), ("down", DOSES[::-1][1:])):
                for d in series:
                    e = switch.settle(float(d), state=e)
                    awake = bool(np.all(switch.is_awake(e)))
                    cx = cortex(1.0 if awake else factor)
                    # Same cortex as that of the variant of the repository.
                    assert cx.parameters == cortex_under_switch(
                        Parameters(), awake, factor
                    )
                    total = np.zeros(TRIALS)
                    for k in range(2 * half):
                        ext = np.zeros((2, TRIALS, n))
                        if k >= half:
                            ext[0, :, v1] += stimulus
                        if awake:
                            ie, _ = cx.currents(state, ext)
                            ext = ext + model_a_current(ie, c.hierarchy, sel, AMPLITUDE)
                        state = cx.step(state, ext, DT, rng)
                        if k >= 2 * half - readout:
                            total += state.r_e[0, :, pf]
                    record[(direction, float(d))] = float(
                        np.mean(total / readout > IGNITION)
                    )
            m = [(d, v) for (s, d), v in record.items() if s == "up"]
            de = [(d, v) for (s, d), v in record.items() if s == "down"]
            lost = next((d for d, v in m if v < 0.5), None)
            returned = next((d for d, v in de if v >= 0.5), None)
            print(
                f" {factor:7.2f} | {stimulus:8.0f} | response lost at {lost} mV "
                "(share of ignited trials just before: "
                f"{dict(m).get(round(lost - 0.1, 2)) if lost else dict(m)[3.0]}) |"
                f" returned at {returned} mV",
                flush=True,
            )


if __name__ == "__main__":
    main()
