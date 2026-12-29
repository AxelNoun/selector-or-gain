"""Decision rules of the discriminating tests, written before any data is opened.

Each rule returns one of three verdicts, so that "not significant" can never be
read as support for the model that predicts no effect (Altman and Bland 1995).
The reasoning, the sources and the measured error rates are in decision 31 of
docs/decisions.md.

Sessions are nested in animals and are not independent (Aarts et al. 2014), so
the unit of analysis is the animal: sessions are averaged within each animal and
every interval is a Student interval on those means. A hierarchical bootstrap
over animals and sessions was tried first and rejected: with fewer than twenty
animals its error rate exceeded the stated one (decision 31).

Two rules:

`presence_verdict`, for a test in which one model predicts an effect and the
other predicts none. The effect counts as absent only when it is shown to be
smaller than a stated share of the effect measured, in the same animals, in a
region where it is established. The positive control must itself be detected,
otherwise the recordings could not have shown the effect and nothing is
concluded (assay sensitivity).

`direction_verdict`, for a test in which the two models predict opposite signs
(Jones and Tukey 2000), and `direction_verdict_groups` for the same rule on two
published groups.

Assumption of both: animal means are independent and close to normal. The
level of the intervals was set so that the error rate also holds with strongly
skewed scores (decisions 31 and 32).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.stats import t as student

__all__ = [
    "ALPHA_FAMILY",
    "ALPHA_INTERVAL",
    "ALPHA_TEST",
    "DISCRIMINATING_TESTS",
    "MIN_ANIMALS",
    "RETAINED_SHARE",
    "Verdict",
    "animal_means",
    "direction_verdict",
    "direction_verdict_groups",
    "presence_verdict",
]

#: Family-wise error rate over the discriminating tests.
ALPHA_FAMILY = 0.05
#: Tests 1, 2 and 3; tests 4 to 7 return no verdict.
DISCRIMINATING_TESTS = 3
#: Bonferroni share of one test: the most a wrong verdict may cost it.
ALPHA_TEST = ALPHA_FAMILY / DISCRIMINATING_TESTS
#: Every interval is two-sided at 1 - ALPHA_INTERVAL, 98.75%. Stricter than the
#: share of a test: at that share a wrong "for B" exceeded it with strongly
#: skewed scores, at this level it does not (decision 32).
ALPHA_INTERVAL = 0.0125
#: Share of the positive-control effect below which an effect counts as absent.
#: Half is the usual retained share of non-inferiority margins (FDA 2016).
RETAINED_SHARE = 0.5
#: Below three animals a variance estimate rests on a single difference.
MIN_ANIMALS = 3


@dataclass(frozen=True)
class Verdict:
    """Outcome of one rule, with the intervals it was read from."""

    label: str  # "A", "B" or "inconclusive"
    reason: str
    intervals: dict[str, tuple[float, float]]
    animals: int


def animal_means(values: np.ndarray, animals: np.ndarray) -> np.ndarray:
    """One mean per animal and per column; NaN where an animal has no session.

    `values` has one row per session. A NaN entry is a region that was not
    recorded in that session, and is skipped.
    """
    values = np.asarray(values, dtype=float)
    if values.ndim == 1:
        values = values[:, None]
    animals = np.asarray(animals)
    if values.shape[0] != animals.shape[0]:
        raise ValueError("one animal label per session is required")
    present = ~np.isnan(values)
    filled = np.where(present, values, 0.0)
    labels = np.unique(animals)
    means = np.full((labels.size, values.shape[1]), np.nan)
    for row, label in enumerate(labels):
        mine = animals == label
        count = present[mine].sum(axis=0)
        total = filled[mine].sum(axis=0)
        means[row] = np.divide(total, count, out=means[row], where=count > 0)
    return means


def _interval(sample: np.ndarray, alpha: float, name: str) -> tuple[float, float]:
    sample = sample[~np.isnan(sample)]
    if sample.size < MIN_ANIMALS:
        raise ValueError(f"{name} is available in fewer than {MIN_ANIMALS} animals")
    half = student.ppf(1 - alpha / 2, sample.size - 1) * sample.std(ddof=1)
    half /= np.sqrt(sample.size)
    return float(sample.mean() - half), float(sample.mean() + half)


def _check_alpha(alpha: float) -> None:
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must lie strictly between 0 and 1")


def presence_verdict(
    effect: np.ndarray,
    control: np.ndarray,
    animals: np.ndarray,
    *,
    alpha: float = ALPHA_INTERVAL,
    share: float = RETAINED_SHARE,
) -> Verdict:
    """Is an effect present (model A) or absent (model B) in the tested region?

    `effect` and `control` hold one null-corrected score per session, NaN where
    the region was not recorded. Only animals in which both regions were
    recorded enter, so that the contrast is paired within animal. "A": the
    effect is above zero and is not shown to be below `share` of the control.
    "B": it is below that share and is not above zero. Anything else is
    inconclusive, including an effect that is both above zero and below the
    share (present but weak).
    """
    _check_alpha(alpha)
    if not 0.0 < share <= 1.0:
        raise ValueError("share must lie in (0, 1]")
    means = animal_means(np.column_stack([effect, control]), animals)
    means = means[~np.isnan(means).any(axis=1)]
    intervals = {
        "effect": _interval(means[:, 0], alpha, "the pair of regions"),
        "control": _interval(means[:, 1], alpha, "the pair of regions"),
        "effect minus share of control": _interval(
            means[:, 0] - share * means[:, 1], alpha, "the pair of regions"
        ),
    }
    n = means.shape[0]
    if intervals["control"][0] <= 0.0:
        reason = "positive control not detected: no assay sensitivity"
        return Verdict("inconclusive", reason, intervals, n)
    present = intervals["effect"][0] > 0.0
    negligible = intervals["effect minus share of control"][1] < 0.0
    if present and not negligible:
        return Verdict("A", "effect above zero and not below the share", intervals, n)
    if negligible and not present:
        return Verdict("B", "effect below the share and not above zero", intervals, n)
    if present and negligible:
        reason = "effect present but below the share"
        return Verdict("inconclusive", reason, intervals, n)
    return Verdict("inconclusive", "interval too wide to decide", intervals, n)


def direction_verdict(
    difference: np.ndarray,
    animals: np.ndarray,
    *,
    positive: str = "A",
    alpha: float = ALPHA_INTERVAL,
) -> Verdict:
    """Sign of a difference on which the two models predict opposite signs.

    `positive` names the model that predicts a difference above zero. The
    verdict is inconclusive whenever the interval contains zero.
    """
    _check_alpha(alpha)
    means = animal_means(difference, animals)[:, 0]
    interval = _interval(means, alpha, "the difference")
    return _read_sign(interval, positive, int((~np.isnan(means)).sum()))


def direction_verdict_groups(
    mean: tuple[float, float],
    sd: tuple[float, float],
    n: tuple[int, int],
    *,
    positive: str = "A",
    alpha: float = ALPHA_INTERVAL,
) -> Verdict:
    """The same rule when an article gives two groups and not the animals.

    Each pair is (treated, control); `sd` is the standard deviation, not the
    standard error. Equal variances are not assumed: the criterion is that of
    Welch (1947, equation 25), with the degrees of freedom of his equation 26
    in which the sample variances stand for the unknown ones.
    """
    _check_alpha(alpha)
    if min(n) < MIN_ANIMALS:
        raise ValueError(f"a group has fewer than {MIN_ANIMALS} animals")
    if min(sd) < 0.0 or max(sd) == 0.0:
        raise ValueError("standard deviations must be non-negative and not both zero")
    squared = (sd[0] ** 2 / n[0], sd[1] ** 2 / n[1])
    error = np.sqrt(sum(squared))
    freedom = sum(squared) ** 2 / (
        squared[0] ** 2 / (n[0] - 1) + squared[1] ** 2 / (n[1] - 1)
    )
    half = student.ppf(1 - alpha / 2, freedom) * error
    centre = mean[0] - mean[1]
    return _read_sign((float(centre - half), float(centre + half)), positive, sum(n))


def _read_sign(interval: tuple[float, float], positive: str, n: int) -> Verdict:
    if positive not in ("A", "B"):
        raise ValueError("positive must be 'A' or 'B'")
    negative = "B" if positive == "A" else "A"
    intervals = {"difference": interval}
    if interval[0] > 0.0:
        return Verdict(positive, "difference above zero", intervals, n)
    if interval[1] < 0.0:
        return Verdict(negative, "difference below zero", intervals, n)
    return Verdict("inconclusive", "interval contains zero", intervals, n)
