"""Detection rates, their uncertainty and a logistic psychometric curve."""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, xlog1py, xlogy
from scipy.stats import chi2, norm


def wilson_interval(
    hits: np.ndarray, trials: np.ndarray, level: float = 0.95
) -> tuple[np.ndarray, np.ndarray]:
    """Wilson score interval, which stays valid for rates near 0 or 1."""
    hits, trials = np.asarray(hits, float), np.asarray(trials, float)
    if np.any(trials <= 0):
        raise ValueError("every intensity needs at least one trial")
    z = norm.ppf(0.5 + level / 2)
    p = hits / trials
    centre = (p + z**2 / (2 * trials)) / (1 + z**2 / trials)
    half = (
        z * np.sqrt(p * (1 - p) / trials + z**2 / (4 * trials**2)) / (1 + z**2 / trials)
    )
    # The limits are exactly 0 and 1 at the extremes; rounding would hide it.
    low = np.where(hits == 0, 0.0, centre - half)
    high = np.where(hits == trials, 1.0, centre + half)
    return low, high


@dataclass(frozen=True)
class LogisticFit:
    midpoint: float  # intensity at half of the upper asymptote
    slope: float
    upper: float  # detection rate reached by strong stimuli
    deviance: float
    degrees_of_freedom: int
    p_value: float  # asymptotic goodness of fit; small values reject the curve

    def __call__(self, intensity: np.ndarray) -> np.ndarray:
        x = np.asarray(intensity, float)
        return self.upper * expit(self.slope * (x - self.midpoint))


def fit_logistic(
    intensity: np.ndarray, hits: np.ndarray, trials: np.ndarray
) -> LogisticFit:
    """Maximum-likelihood logistic curve from 0 to a free upper asymptote."""
    x, k, n = (np.asarray(v, float) for v in (intensity, hits, trials))
    if x.size < 4:
        raise ValueError("at least four intensities are needed")
    if np.any(n <= 0):
        raise ValueError("every intensity needs at least one trial")
    if k.sum() in (0, n.sum()):
        raise ValueError("the curve is not identified when all outcomes are equal")
    centre, scale = x.mean(), x.std()

    def log_likelihood(p):
        return np.sum(xlogy(k, p) + xlog1py(n - k, -p))

    def curve(theta):
        rate = expit(theta[2]) * expit(theta[0] + theta[1] * (x - centre) / scale)
        return np.clip(rate, 1e-12, 1 - 1e-12)

    # Several starting slopes, because the likelihood can have local maxima.
    fits = [
        minimize(
            lambda theta: -log_likelihood(curve(theta)),
            [0.0, slope, 1.0],
            method="Nelder-Mead",
            options={"maxiter": 5000, "xatol": 1e-8, "fatol": 1e-10},
        )
        for slope in (1.0, 5.0, 20.0)
    ]
    best = min(fits, key=lambda fit: fit.fun)
    intercept, gradient, asymptote = best.x
    deviance = max(2 * (log_likelihood(k / n) + best.fun), 0.0)
    dof = x.size - 3
    return LogisticFit(
        midpoint=centre - intercept * scale / gradient,
        slope=gradient / scale,
        upper=float(expit(asymptote)),
        deviance=deviance,
        degrees_of_freedom=dof,
        p_value=float(chi2.sf(deviance, dof)),
    )
