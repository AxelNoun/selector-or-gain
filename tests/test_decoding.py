import numpy as np
import pytest

from selector_or_gain.analysis import decoding


def trials(signal, n=30, units=6, seed=0):
    rng = np.random.default_rng(seed)
    y = np.tile([0, 1], n // 2)
    x = rng.poisson(4.0, size=(n, units)).astype(float)
    x[:, 0] += signal * y
    return x, y


def test_a_strong_signal_is_decoded_and_noise_is_not(monkeypatch):
    monkeypatch.setattr(decoding, "PERMUTATIONS", 8)
    monkeypatch.setattr(decoding, "RUNS", 2)
    strata = np.zeros(30)
    score, raw, null = decoding.corrected_score(*trials(8.0), strata)
    assert raw > 0.9 and abs(null - 0.5) < 0.1 and score > 0.3
    score, _, _ = decoding.corrected_score(*trials(0.0), strata)
    assert abs(score) < 0.25


def test_the_null_keeps_what_the_strata_predict(monkeypatch):
    monkeypatch.setattr(decoding, "PERMUTATIONS", 8)
    monkeypatch.setattr(decoding, "RUNS", 2)
    x, y = trials(8.0)
    score, raw, null = decoding.corrected_score(x, y, strata=y)
    assert abs(score) < 0.05 and null > 0.9


def test_the_score_is_reproducible_and_small_classes_are_refused(monkeypatch):
    x, y = trials(2.0)
    assert decoding.nested_accuracy(x, y, 1) == decoding.nested_accuracy(x, y, 1)
    monkeypatch.setattr(decoding, "PERMUTATIONS", 4)
    monkeypatch.setattr(decoding, "RUNS", 2)
    strata = np.zeros(30)
    serial = decoding.corrected_score(x, y, strata)
    assert serial == decoding.corrected_score(x, y, strata, n_jobs=2)
    with pytest.raises(ValueError, match="fewer than 5"):
        decoding.nested_accuracy(x[:8], np.array([0] * 4 + [1] * 4), 1)


def test_a_signal_carried_by_the_covariate_is_removed(monkeypatch):
    monkeypatch.setattr(decoding, "PERMUTATIONS", 8)
    monkeypatch.setattr(decoding, "RUNS", 2)
    x, y = trials(0.0, n=60)
    rng = np.random.default_rng(1)
    covariate = 8.0 * y + rng.normal(size=y.size)
    x[:, 0] += covariate
    strata = np.zeros(y.size)
    assert decoding.corrected_score(x, y, strata)[1] > 0.9
    with_covariate = np.column_stack([covariate, x])
    score, _, _ = decoding.corrected_score(with_covariate, y, strata, covariates=1)
    assert abs(score) < 0.25
    out = decoding.RegressOut(1).fit(with_covariate)
    assert out.transform(with_covariate).shape == x.shape
