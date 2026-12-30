"""Rejected bootstrap form of the decision rules of the discriminating tests.

Every interval comes from a hierarchical bootstrap: animals are resampled
first, then sessions within each drawn animal (Saravanan, Berman and Sober
2020). This form was rejected on its measured error rate and replaced by the
rule of src/selector_or_gain/analysis/verdict.py; it is kept so that
regle_bootstrap_taux.py can regenerate the rates of decision 31 of
docs/decisions.md.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

__all__ = [
    "ALPHA_FAMILY",
    "ALPHA_TEST",
    "DISCRIMINATING_TESTS",
    "RETAINED_SHARE",
    "Verdict",
    "direction_verdict",
    "hierarchical_bootstrap",
    "presence_verdict",
]

#: Family-wise error rate over the discriminating tests.
ALPHA_FAMILY = 0.05
#: Tests 1, 2 and 3; tests 4 to 7 return no verdict.
DISCRIMINATING_TESTS = 3
#: Bonferroni share of one test. Every interval is two-sided at 1 - ALPHA_TEST.
ALPHA_TEST = ALPHA_FAMILY / DISCRIMINATING_TESTS
#: Share of the positive-control effect below which an effect counts as absent.
#: Half is the usual retained share of non-inferiority margins (FDA 2016).
RETAINED_SHARE = 0.5
#: Default number of bootstrap replicates and default seed.
N_BOOT = 10_000
SEED = 20261228
#: Fewer animals than this and the interval is not computed at all.
MIN_ANIMALS = 2


@dataclass(frozen=True)
class Verdict:
    """Outcome of one rule, with the intervals it was read from."""

    label: str  # "A", "B" or "inconclusive"
    reason: str
    intervals: dict[str, tuple[float, float]]


def hierarchical_bootstrap(
    values: np.ndarray,
    animals: np.ndarray,
    *,
    n_boot: int = N_BOOT,
    seed: int = SEED,
) -> np.ndarray:
    """Bootstrap means of the columns of `values`, sessions nested in animals.

    `values` has one row per session and one column per quantity; a missing
    quantity (region not recorded in that session) is NaN and is skipped in the
    mean of its column. Returns an array of shape (n_boot, columns). A replicate
    in which a column has no session at all is NaN for that column.
    """
    values = np.asarray(values, dtype=float)
    if values.ndim == 1:
        values = values[:, None]
    animals = np.asarray(animals)
    if values.shape[0] != animals.shape[0]:
        raise ValueError("one animal label per session is required")
    if n_boot < 1:
        raise ValueError("n_boot must be positive")
    labels = np.unique(animals)
    if labels.size < MIN_ANIMALS:
        raise ValueError("at least two animals are needed to resample animals")
    rng = np.random.default_rng(seed)
    present = ~np.isnan(values)
    filled = np.where(present, values, 0.0)
    sums = np.zeros((n_boot, values.shape[1]))
    counts = np.zeros((n_boot, values.shape[1]))
    draws = rng.integers(labels.size, size=(n_boot, labels.size))
    for index, label in enumerate(labels):
        rows = np.flatnonzero(animals == label)
        replicate = np.nonzero(draws == index)[0]  # one entry per time drawn
        picked = rows[rng.integers(rows.size, size=(replicate.size, rows.size))]
        np.add.at(sums, replicate, filled[picked].sum(axis=1))
        np.add.at(counts, replicate, present[picked].sum(axis=1))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(counts > 0, sums / counts, np.nan)


def _interval(replicates: np.ndarray, alpha: float) -> tuple[float, float]:
    low, high = np.nanquantile(replicates, [alpha / 2, 1 - alpha / 2])
    return float(low), float(high)


def _check_alpha(alpha: float) -> None:
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must lie strictly between 0 and 1")


def presence_verdict(
    effect: np.ndarray,
    control: np.ndarray,
    animals: np.ndarray,
    *,
    alpha: float = ALPHA_TEST,
    share: float = RETAINED_SHARE,
    n_boot: int = N_BOOT,
    seed: int = SEED,
) -> Verdict:
    """Is an effect present (model A) or absent (model B) in the tested region?

    `effect` and `control` hold one null-corrected score per session, NaN where
    the region was not recorded. "A": the effect is above zero and is not shown
    to be below `share` of the control. "B": it is below that share and is not
    above zero. Anything else is inconclusive, including an effect that is both
    above zero and below the share (present but weak).
    """
    _check_alpha(alpha)
    if not 0.0 < share <= 1.0:
        raise ValueError("share must lie in (0, 1]")
    effect, control = np.asarray(effect, float), np.asarray(control, float)
    for name, column in (("effect", effect), ("control", control)):
        if np.unique(np.asarray(animals)[~np.isnan(column)]).size < MIN_ANIMALS:
            raise ValueError(f"{name} is recorded in fewer than two animals")
    replicates = hierarchical_bootstrap(
        np.column_stack([effect, control]), animals, n_boot=n_boot, seed=seed
    )
    intervals = {
        "effect": _interval(replicates[:, 0], alpha),
        "control": _interval(replicates[:, 1], alpha),
        "effect minus share of control": _interval(
            replicates[:, 0] - share * replicates[:, 1], alpha
        ),
    }
    if intervals["control"][0] <= 0.0:
        return Verdict(
            "inconclusive",
            "positive control not detected: no assay sensitivity",
            intervals,
        )
    present = intervals["effect"][0] > 0.0
    negligible = intervals["effect minus share of control"][1] < 0.0
    if present and not negligible:
        return Verdict("A", "effect above zero and not below the share", intervals)
    if negligible and not present:
        return Verdict("B", "effect below the share and not above zero", intervals)
    if present and negligible:
        return Verdict("inconclusive", "effect present but below the share", intervals)
    return Verdict("inconclusive", "interval too wide to decide", intervals)


def direction_verdict(
    difference: np.ndarray,
    animals: np.ndarray,
    *,
    positive: str = "A",
    alpha: float = ALPHA_TEST,
    n_boot: int = N_BOOT,
    seed: int = SEED,
) -> Verdict:
    """Sign of a difference on which the two models predict opposite signs.

    `positive` names the model that predicts a difference above zero. The
    verdict is inconclusive whenever the interval contains zero.
    """
    _check_alpha(alpha)
    if positive not in ("A", "B"):
        raise ValueError("positive must be 'A' or 'B'")
    negative = "B" if positive == "A" else "A"
    replicates = hierarchical_bootstrap(difference, animals, n_boot=n_boot, seed=seed)
    interval = _interval(replicates[:, 0], alpha)
    intervals = {"difference": interval}
    if interval[0] > 0.0:
        return Verdict(positive, "difference above zero", intervals)
    if interval[1] < 0.0:
        return Verdict(negative, "difference below zero", intervals)
    return Verdict("inconclusive", "interval contains zero", intervals)
