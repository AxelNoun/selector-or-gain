"""Null-corrected decoding score of tests 1 and 2.

The decoder is the one frozen in `predictions/test-1-brainstem-specificity.md`:
logistic regression with an L1 penalty, classes weighted by the inverse of
their frequency, nested cross-validation, balanced accuracy averaged over
runs with fixed seeds, minus the mean of a permutation null.

Three points the frozen file leaves open are set here and reported with every
result: the grid of penalties, the number of inner folds when a class has
fewer than five training trials, and one run per permutation of the null.
"""

import warnings

import numpy as np
from joblib import Parallel, delayed
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline

OUTER_FOLDS = 5
INNER_FOLDS = 5
RUNS = 10
PERMUTATIONS = 200
PENALTIES = (0.01, 0.1, 1.0, 10.0, 100.0)
SEED = 20261229


class RegressOut(TransformerMixin, BaseEstimator):
    """Remove from the other columns what the first `n` columns predict linearly.

    Fitted on the training trials of each fold, so that no held-out trial
    enters the regression.
    """

    def __init__(self, n: int = 1):
        self.n = n

    def _design(self, x: np.ndarray) -> np.ndarray:
        return np.column_stack([np.ones(len(x)), x[:, : self.n]])

    def fit(self, x: np.ndarray, y: np.ndarray | None = None) -> "RegressOut":
        self.coef_ = np.linalg.lstsq(self._design(x), x[:, self.n :], rcond=None)[0]
        return self

    def transform(self, x: np.ndarray) -> np.ndarray:
        return x[:, self.n :] - self._design(x) @ self.coef_


def nested_accuracy(
    x: np.ndarray, y: np.ndarray, seed: int, covariates: int = 0
) -> float:
    """Balanced accuracy of held-out predictions pooled over the outer folds.

    The first `covariates` columns of `x` are regressed out of the others.
    """
    if np.bincount(y, minlength=2).min() < OUTER_FOLDS:
        raise ValueError(f"a class has fewer than {OUTER_FOLDS} trials")
    predicted = np.empty_like(y)
    outer = StratifiedKFold(OUTER_FOLDS, shuffle=True, random_state=seed)
    for train, test in outer.split(x, y):
        model = LogisticRegression(l1_ratio=1.0, class_weight="balanced")
        grid = {"alpha": list(PENALTIES)}
        if covariates:
            model = Pipeline([("out", RegressOut(covariates)), ("decoder", model)])
            grid = {"decoder__alpha": list(PENALTIES)}
        folds = min(INNER_FOLDS, int(np.bincount(y[train]).min()))
        if folds >= 2:
            inner = StratifiedKFold(folds, shuffle=True, random_state=seed)
            model = GridSearchCV(
                model,
                grid,
                scoring="balanced_accuracy",
                cv=inner,
            )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            predicted[test] = model.fit(x[train], y[train]).predict(x[test])
    return float(balanced_accuracy_score(y, predicted))


def permute_within(
    y: np.ndarray, strata: np.ndarray, rng: np.random.Generator
) -> np.ndarray:
    shuffled = y.copy()
    for level in np.unique(strata):
        mine = np.flatnonzero(strata == level)
        shuffled[mine] = y[rng.permutation(mine)]
    return shuffled


def corrected_score(
    x: np.ndarray,
    y: np.ndarray,
    strata: np.ndarray,
    *,
    seed: int = SEED,
    n_jobs: int = 1,
    covariates: int = 0,
) -> tuple[float, float, float]:
    """Score, raw balanced accuracy and mean of the null, for one session.

    The null permutes the labels within each level of `strata`, so that what
    the levels alone predict is removed from the score. The result does not
    depend on `n_jobs`: every permutation is drawn before any fit.
    """
    y = np.asarray(y).astype(int)
    rng = np.random.default_rng(seed)
    labels = [y] * RUNS
    labels += [permute_within(y, strata, rng) for _ in range(PERMUTATIONS)]
    seeds = [*range(seed, seed + RUNS), *range(seed, seed + PERMUTATIONS)]
    scores = Parallel(n_jobs=n_jobs)(
        delayed(nested_accuracy)(x, label, s, covariates)
        for label, s in zip(labels, seeds, strict=True)
    )
    raw, null = np.mean(scores[:RUNS]), np.mean(scores[RUNS:])
    return float(raw - null), float(raw), float(null)


def corrected_score_against(
    x: np.ndarray,
    y: np.ndarray,
    null_labels: np.ndarray,
    *,
    seed: int = SEED,
    n_jobs: int = 1,
    covariates: int = 0,
) -> tuple[float, float, float]:
    """The score of `corrected_score` against label vectors drawn elsewhere.

    For a task whose generative process is published, the null is the score of
    the same decoder on the labels of pseudo-sessions, one row of `null_labels`
    each, and not a permutation of the labels of the session.
    """
    y = np.asarray(y).astype(int)
    null_labels = np.asarray(null_labels).astype(int)
    if null_labels.ndim != 2 or null_labels.shape[1] != y.size:
        raise ValueError("one row of labels per null draw, one column per trial")
    labels = [y] * RUNS + list(null_labels)
    seeds = [*range(seed, seed + RUNS), *range(seed, seed + len(null_labels))]
    scores = Parallel(n_jobs=n_jobs)(
        delayed(nested_accuracy)(x, label, s, covariates)
        for label, s in zip(labels, seeds, strict=True)
    )
    raw, null = np.mean(scores[:RUNS]), np.mean(scores[RUNS:])
    return float(raw - null), float(raw), float(null)
