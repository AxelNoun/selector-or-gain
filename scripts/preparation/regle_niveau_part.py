"""Level of the intervals and share of the control: what each one costs.

Consumes: nothing (no experimental data).
Produces: a table on standard output.
Assumption: same synthetic data as regle_decision_taux.py, Student interval on
            the animal means. Two things are varied: (1) the level alpha of
            each interval, to find the one that keeps the worst error rate,
            strongly skewed scores included, below the share of one test
            (0.05 / 3); (2) the share of the positive control, 0.25, 0.5 and
            0.75. Worst case taken over 3 to 40 animals, noise of 0.5, 1 and 2
            times the control, correlation 0 and 0.5.

Usage: python scripts/preparation/regle_niveau_part.py [seed]
"""

import sys

import numpy as np
from scipy.stats import t as student

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261228
DATASETS = 20000
SESSIONS = 2
ANIMALS = (3, 5, 7, 10, 20, 40)
NOISES = (0.5, 1.0, 2.0)
ALPHAS = (0.05 / 3, 0.0125, 0.01)
SHARES = (0.25, 0.5, 0.75)
BUDGET = 0.05 / 3


def bounds(x, alpha):
    n = x.shape[1]
    m, s = x.mean(1), x.std(1, ddof=1)
    h = student.ppf(1 - alpha / 2, n - 1) * s / np.sqrt(n)
    return m - h, m + h


def main() -> None:
    rng = np.random.default_rng(SEED)
    print(
        f"{DATASETS} datasets per condition, seed {SEED}; "
        f"error budget per test {BUDGET:.4f}"
    )
    worst = {}
    detail = {}
    for shape in ("gaussian", "skewed"):

        def noise(sd, size, shape=shape):
            if shape == "gaussian":
                return rng.normal(0, sd, size)
            return rng.exponential(sd, size) - sd

        for corr in (0.0, 0.5):
            for sigma in NOISES:
                for n in ANIMALS:

                    def draw(mean, shared, sigma=sigma, corr=corr, n=n):
                        return (
                            mean
                            + shared
                            + noise(sigma * np.sqrt(1 - corr), (DATASETS, n))
                            + noise(sigma, (DATASETS, n, SESSIONS)).mean(2)
                        )

                    for share in SHARES:
                        datasets = {}
                        for name, effect in (
                            ("B", 0.0),
                            ("boundary", share),
                            ("A", 1.0),
                        ):
                            shared = noise(sigma * np.sqrt(corr), (DATASETS, n))
                            datasets[name] = (draw(effect, shared), draw(1.0, shared))
                        for alpha in ALPHAS:
                            r = {}
                            for name, (e, c) in datasets.items():
                                assay = bounds(c, alpha)[0] > 0
                                present = bounds(e, alpha)[0] > 0
                                negligible = bounds(e - share * c, alpha)[1] < 0
                                r[name] = (
                                    np.mean(assay & present & ~negligible),
                                    np.mean(assay & negligible & ~present),
                                )
                            k = (shape, share, alpha)
                            p = worst.setdefault(k, [0.0, 0.0])
                            p[0] = max(p[0], r["B"][0])
                            p[1] = max(p[1], r["boundary"][1])
                            if corr == 0.0 and sigma == 0.5 and shape == "gaussian":
                                detail[(share, alpha, n)] = (r["A"][0], r["B"][1])
    print(
        "\nWORST ERROR RATE: shape | share | alpha of the interval | false A "
        "| false B | within budget"
    )
    for (shape, share, alpha), p in worst.items():
        print(
            f" {shape:11} | {share:.2f} | {alpha:.4f} | {p[0]:.4f} | {p[1]:.4f} "
            f"| {max(p) <= BUDGET}"
        )
    print(
        "\nRIGHT VERDICTS, gaussian, noise 0.5, correlation 0: share | alpha "
        "| animals | right A (effect = control) | right B (no effect)"
    )
    for (share, alpha, n), (a, b) in detail.items():
        print(f" {share:.2f} | {alpha:.4f} | {n:3d} | {a:.4f} | {b:.4f}")


if __name__ == "__main__":
    main()
