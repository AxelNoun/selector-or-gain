"""Error rates of the retained decision rule, on synthetic data.

Consumes: nothing (no experimental data).
Produces: a table on standard output.
Assumption: score per session = true mean + random effect of the animal +
            session noise, with a standard deviation equal to <noise> times the
            effect of the positive control (set to 1). Two sessions per animal,
            both regions recorded in every animal. Shape: gaussian, or skewed
            (centred exponential, same standard deviation). Correlation: share
            of the animal effect common to the two regions (0 or 0.5). No
            experimental data: this measures what the rule returns when the
            truth is known. Nominal rate per side: alpha of the test / 2.
            The intervals are at 1 - alpha of the test, the level of the rule
            when these rates were measured, before it was raised to 98.75%.

Usage: python scripts/preparation/regle_decision_taux.py [seed]
"""

import sys

import numpy as np

from selector_or_gain.analysis.verdict import (
    ALPHA_TEST,
    RETAINED_SHARE,
    presence_verdict,
)

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261228
DATASETS = 10000
SESSIONS = 2
ANIMALS = (3, 5, 10, 20, 40)
NOISES = (0.5, 1.0, 2.0)
TRUTHS = (("B true", 0.0), ("boundary", RETAINED_SHARE), ("A true", 1.0))


def main() -> None:
    rng = np.random.default_rng(SEED)
    print(
        f"{DATASETS} datasets per line, seed {SEED}, "
        f"alpha per test {ALPHA_TEST:.4f} "
        f"(nominal per side {ALPHA_TEST / 2:.4f}), share {RETAINED_SHARE}"
    )
    print(
        " shape       | corr | noise | animals | truth     | verdict A | verdict B "
        "| inconclusive  | control not detected"
    )
    for shape in ("gaussian", "skewed"):

        def noise(sd, size, shape=shape):
            if shape == "gaussian":
                return rng.normal(0, sd, size)
            return rng.exponential(sd, size) - sd

        for corr in (0.0, 0.5):
            for sigma in NOISES:
                for n in ANIMALS:
                    animals = np.repeat(np.arange(n), SESSIONS)
                    for name, effect in TRUTHS:
                        counts = {"A": 0, "B": 0, "inconclusive": 0}
                        undetected = 0
                        for _ in range(DATASETS):
                            shared = noise(sigma * np.sqrt(corr), n)
                            e = (
                                effect
                                + (shared + noise(sigma * np.sqrt(1 - corr), n))[
                                    animals
                                ]
                                + noise(sigma, animals.size)
                            )
                            c = (
                                1.0
                                + (shared + noise(sigma * np.sqrt(1 - corr), n))[
                                    animals
                                ]
                                + noise(sigma, animals.size)
                            )
                            verdict = presence_verdict(e, c, animals, alpha=ALPHA_TEST)
                            counts[verdict.label] += 1
                            undetected += "assay" in verdict.reason
                        print(
                            f" {shape:11} | {corr:4.1f} | {sigma:5.1f} | {n:7d} "
                            f"| {name:9} | {counts['A'] / DATASETS:9.4f} "
                            f"| {counts['B'] / DATASETS:9.4f} "
                            f"| {counts['inconclusive'] / DATASETS:13.4f} "
                            f"| {undetected / DATASETS:.4f}",
                            flush=True,
                        )


if __name__ == "__main__":
    main()
