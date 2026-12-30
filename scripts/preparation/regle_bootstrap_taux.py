"""Error rates of the three-way decision rule in its bootstrap form, on synthetic
data.

Consumes: nothing (no experimental data).
Produces: a table on standard output.
Assumption: score per session = true mean + random effect of the animal +
            session noise, both gaussian, with a standard deviation equal to
            <relative standard deviation> times the effect of the positive
            control (set to 1). Two sessions per animal, both regions recorded
            in every session, with independent draws. No experimental data:
            this only measures what the rule returns when the truth is known.

Usage: python scripts/preparation/regle_bootstrap_taux.py
       <relative standard deviation> [seed]
"""

import sys

import numpy as np
from verdict_bootstrap import ALPHA_TEST, RETAINED_SHARE, presence_verdict

NOISE = float(sys.argv[1])
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 20261228
DATASETS = 2000
N_BOOT = 2000
SESSIONS = 2
ANIMALS = (5, 10, 20, 40)
TRUTHS = (
    ("B true: no effect", 0.0),
    ("boundary: effect = share of control", RETAINED_SHARE),
    ("A true: effect = control", 1.0),
)


def main() -> None:
    rng = np.random.default_rng(SEED)
    print(
        f"noise {NOISE} x control, {DATASETS} datasets, {N_BOOT} replicates, "
        f"alpha per test {ALPHA_TEST:.4f}, share {RETAINED_SHARE}"
    )
    print(
        " animals | truth                                 | verdict A | verdict B "
        "| inconclusive  | of which control not detected"
    )
    for n in ANIMALS:
        animals = np.repeat(np.arange(n), SESSIONS)
        for name, effect in TRUTHS:
            counts = {"A": 0, "B": 0, "inconclusive": 0}
            undetected = 0
            for _ in range(DATASETS):

                def draw(mean, n=n, animals=animals):
                    return (
                        mean
                        + rng.normal(0, NOISE, n)[animals]
                        + rng.normal(0, NOISE, animals.size)
                    )

                v = presence_verdict(
                    draw(effect),
                    draw(1.0),
                    animals,
                    n_boot=N_BOOT,
                    seed=int(rng.integers(2**31)),
                )
                counts[v.label] += 1
                undetected += "assay" in v.reason
            print(
                f" {n:7d} | {name:37} | {counts['A'] / DATASETS:9.4f} "
                f"| {counts['B'] / DATASETS:9.4f} "
                f"| {counts['inconclusive'] / DATASETS:13.4f} "
                f"| {undetected / DATASETS:.4f}",
                flush=True,
            )


if __name__ == "__main__":
    main()
