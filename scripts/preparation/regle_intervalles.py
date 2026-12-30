"""Which interval keeps its error rate when the scores are skewed?

Consumes: nothing (no experimental data).
Produces: a table on standard output.
Assumption: same synthetic data as regle_decision_taux.py (mean per animal =
            truth + animal effect + mean of two session noises), gaussian and
            skewed (centred exponential) shapes. Three intervals on the animal
            means, at the same level: Student; Johnson 1978 (Student shifted by
            mu3 / (6 s^2 n)); studentised bootstrap (499 replicates, on the
            first 2000 datasets only, for computing time: its standard error is
            therefore larger). Criterion fixed before the output was read: the
            interval retained is the one whose worst error rate, over all
            conditions, stays below the nominal rate plus two Monte Carlo
            standard errors; in case of a tie, the most powerful.

Usage: python scripts/preparation/regle_intervalles.py <gaussian|skewed> \
           <correlation> [seed]
"""

import sys

import numpy as np
from scipy.stats import t as student

ALPHA = 0.05 / 3
SHARE = 0.5
SHAPE = sys.argv[1]
CORR = float(sys.argv[2])
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 20261228
BOOT_DATASETS = 2000
DATASETS = 10000
REPLICATES = 499
SESSIONS = 2
ANIMALS = (3, 5, 7, 10, 20, 40)
NOISES = (0.5, 1.0, 2.0)


def student_bounds(x):
    n = x.shape[1]
    m, s = x.mean(1), x.std(1, ddof=1)
    h = student.ppf(1 - ALPHA / 2, n - 1) * s / np.sqrt(n)
    return m - h, m + h


def johnson_bounds(x):
    n = x.shape[1]
    m, s = x.mean(1), x.std(1, ddof=1)
    mu3 = ((x - m[:, None]) ** 3).mean(1)
    centre = m + mu3 / (6 * s**2 * n)
    h = student.ppf(1 - ALPHA / 2, n - 1) * s / np.sqrt(n)
    return centre - h, centre + h


def bootstrap_t_bounds(x, rng):
    j, n = x.shape
    m, s = x.mean(1), x.std(1, ddof=1)
    low, high = np.empty(j), np.empty(j)
    for start in range(0, j, 500):
        block = x[start : start + 500]
        idx = rng.integers(n, size=(block.shape[0], REPLICATES, n))
        drawn = np.take_along_axis(block[:, None, :], idx, axis=2)
        mb, sb = drawn.mean(2), drawn.std(2, ddof=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            tb = (mb - m[start : start + 500, None]) / (sb / np.sqrt(n))
        tb = np.where(np.isfinite(tb), tb, np.nan)
        q_low = np.nanquantile(tb, ALPHA / 2, axis=1)
        q_high = np.nanquantile(tb, 1 - ALPHA / 2, axis=1)
        error = s[start : start + 500] / np.sqrt(n)
        low[start : start + 500] = m[start : start + 500] - q_high * error
        high[start : start + 500] = m[start : start + 500] - q_low * error
    return low, high


def main() -> None:
    rng = np.random.default_rng(SEED)
    nominal = ALPHA / 2
    mc_error = np.sqrt(nominal * (1 - nominal) / DATASETS)
    print(
        f"{DATASETS} datasets per condition, seed {SEED}, "
        f"nominal per side {nominal:.4f}, "
        f"Monte Carlo standard error {mc_error:.4f}, "
        f"threshold {nominal + 2 * mc_error:.4f}"
    )
    print(
        " interval    | shape       | corr | noise | animals | false A, B true "
        "| false B, boundary  | right A, A true  | right B, B true"
    )
    worst = {}
    for shape in (SHAPE,):

        def noise(sd, size, shape=shape):
            if shape == "gaussian":
                return rng.normal(0, sd, size)
            return rng.exponential(sd, size) - sd

        for corr in (CORR,):
            for sigma in NOISES:
                for n in ANIMALS:
                    data = {}
                    for name, effect in (("B", 0.0), ("boundary", SHARE), ("A", 1.0)):
                        shared = noise(sigma * np.sqrt(corr), (DATASETS, n))
                        e = (
                            effect
                            + shared
                            + noise(sigma * np.sqrt(1 - corr), (DATASETS, n))
                            + noise(sigma, (DATASETS, n, SESSIONS)).mean(2)
                        )
                        c = (
                            1.0
                            + shared
                            + noise(sigma * np.sqrt(1 - corr), (DATASETS, n))
                            + noise(sigma, (DATASETS, n, SESSIONS)).mean(2)
                        )
                        data[name] = (e, c)
                    for interval, f in (
                        ("Student", student_bounds),
                        ("Johnson", johnson_bounds),
                        (
                            "bootstrap-t",
                            lambda x: bootstrap_t_bounds(x[:BOOT_DATASETS], rng),
                        ),
                    ):
                        rates = {}
                        for name, (e, c) in data.items():
                            e_low, _ = f(e)
                            c_low, _ = f(c)
                            _, d_high = f(e - SHARE * c)
                            assay = c_low > 0
                            present, negligible = e_low > 0, d_high < 0
                            rates[name] = (
                                np.mean(assay & present & ~negligible),
                                np.mean(assay & negligible & ~present),
                            )
                        row = (
                            rates["B"][0],
                            rates["boundary"][1],
                            rates["A"][0],
                            rates["B"][1],
                        )
                        p = worst.setdefault(interval, [0.0, 0.0, 0.0, 0.0])
                        p[0], p[1] = max(p[0], row[0]), max(p[1], row[1])
                        p[2] += row[2]
                        p[3] += row[3]
                        print(
                            f" {interval:11} | {shape:11} | {corr:4.1f} "
                            f"| {sigma:5.1f} | {n:7d} | {row[0]:15.4f} "
                            f"| {row[1]:18.4f} | {row[2]:16.4f} | {row[3]:.4f}",
                            flush=True,
                        )
    conditions = len(NOISES) * len(ANIMALS)
    print(
        "\nSUMMARY: interval | worst false A | worst false B | mean right A "
        "| mean right B"
    )
    for k, p in worst.items():
        print(
            f" {k:11} | {p[0]:.4f} | {p[1]:.4f} | {p[2] / conditions:.4f} "
            f"| {p[3] / conditions:.4f}"
        )


if __name__ == "__main__":
    main()
