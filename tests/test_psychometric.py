import numpy as np
import pytest
from scipy.stats import binomtest

from selector_or_gain.analysis.psychometric import fit_logistic, wilson_interval


@pytest.mark.parametrize("hits", [0, 1, 25, 50])
def test_wilson_interval_matches_scipy(hits):
    reference = binomtest(hits, 50).proportion_ci(method="wilson")
    low, high = wilson_interval(hits, 50)
    assert low == pytest.approx(reference.low, abs=1e-12)
    assert high == pytest.approx(reference.high, abs=1e-12)


def test_known_curve_is_recovered():
    x = np.linspace(100, 400, 13)
    n = np.full(x.size, 20000)
    truth = 0.7 / (1 + np.exp(-0.05 * (x - 220)))
    fit = fit_logistic(x, np.random.default_rng(0).binomial(n, truth), n)
    assert fit.midpoint == pytest.approx(220, abs=1.5)
    assert fit.slope == pytest.approx(0.05, rel=0.05)
    assert fit.upper == pytest.approx(0.7, abs=0.01)
    assert fit.degrees_of_freedom == 10
    assert fit.p_value > 0.001


def test_a_non_monotonic_curve_is_rejected():
    hits = np.array([0, 90, 10, 90, 10, 90])
    fit = fit_logistic(np.arange(6), hits, np.full(6, 100))
    assert fit.p_value < 1e-6


def test_unidentified_curves_are_refused():
    n = np.full(5, 10)
    with pytest.raises(ValueError, match="equal"):
        fit_logistic(np.arange(5), np.zeros(5), n)
    with pytest.raises(ValueError, match="four"):
        fit_logistic(np.arange(3), [0, 5, 10], n[:3])
    with pytest.raises(ValueError, match="trial"):
        wilson_interval(0, 0)
