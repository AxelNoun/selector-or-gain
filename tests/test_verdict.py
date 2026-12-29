"""The decision rules return the verdict they are documented to return."""

import numpy as np
import pytest
from scipy.stats import ttest_1samp, ttest_ind

from selector_or_gain.analysis.verdict import (
    ALPHA_FAMILY,
    ALPHA_INTERVAL,
    ALPHA_TEST,
    DISCRIMINATING_TESTS,
    animal_means,
    direction_verdict,
    direction_verdict_groups,
    presence_verdict,
)

ANIMALS = np.repeat(np.arange(12), 3)


def sessions(mean: float, seed: int, spread: float = 0.02) -> np.ndarray:
    """Session scores with an animal offset, so sessions are not independent."""
    rng = np.random.default_rng(seed)
    offset = rng.normal(0.0, spread, 12)[ANIMALS]
    return mean + offset + rng.normal(0.0, spread, ANIMALS.size)


def test_the_family_rate_is_split_over_the_discriminating_tests() -> None:
    assert ALPHA_TEST * DISCRIMINATING_TESTS == pytest.approx(ALPHA_FAMILY)


def test_the_intervals_are_stricter_than_the_share_of_a_test() -> None:
    """The margin that keeps the error rate with skewed scores (decision 32)."""
    assert ALPHA_INTERVAL < ALPHA_TEST


def test_the_default_interval_is_at_the_stated_level() -> None:
    values = sessions(0.1, seed=2)
    default = direction_verdict(values, ANIMALS)
    explicit = direction_verdict(values, ANIMALS, alpha=ALPHA_INTERVAL)
    assert default.intervals == explicit.intervals


def test_sessions_are_averaged_within_each_animal() -> None:
    values = np.array([1.0, 3.0, 10.0, np.nan, np.nan])
    means = animal_means(values, np.array(["a", "a", "b", "b", "c"]))
    assert means[:2, 0] == pytest.approx([2.0, 10.0])
    assert np.isnan(means[2, 0])  # not recorded, which is not a score of zero


def test_the_interval_is_the_student_interval_of_the_animal_means() -> None:
    values = sessions(0.1, seed=1)
    verdict = direction_verdict(values, ANIMALS, alpha=0.05)
    reference = ttest_1samp(animal_means(values, ANIMALS)[:, 0], 0.0)
    low, high = reference.confidence_interval(0.95)
    assert verdict.intervals["difference"] == pytest.approx((low, high))
    assert verdict.animals == 12


def test_presence_verdict_for_a() -> None:
    verdict = presence_verdict(sessions(0.10, 7), sessions(0.10, 8), ANIMALS)
    assert verdict.label == "A"


def test_presence_verdict_for_b() -> None:
    verdict = presence_verdict(sessions(0.0, 9), sessions(0.10, 10), ANIMALS)
    assert verdict.label == "B"


def test_a_weak_but_present_effect_is_inconclusive() -> None:
    verdict = presence_verdict(
        sessions(0.03, 11, spread=0.005), sessions(0.10, 12, spread=0.005), ANIMALS
    )
    assert verdict.label == "inconclusive"
    assert "present but below" in verdict.reason


def test_no_verdict_without_a_detected_positive_control() -> None:
    """Absence in the tested region means nothing if the control is absent too."""
    verdict = presence_verdict(sessions(0.0, 13), sessions(0.0, 14), ANIMALS)
    assert verdict.label == "inconclusive"
    assert "assay sensitivity" in verdict.reason


def test_a_noisy_effect_is_inconclusive() -> None:
    verdict = presence_verdict(
        sessions(0.03, 15, spread=0.2), sessions(0.10, 16), ANIMALS
    )
    assert verdict.label == "inconclusive"


def test_only_animals_with_both_regions_enter_the_presence_rule() -> None:
    effect = sessions(0.10, 17)
    effect[ANIMALS >= 8] = np.nan
    verdict = presence_verdict(effect, sessions(0.10, 18), ANIMALS)
    assert verdict.animals == 8


def test_direction_verdict_names_the_model_of_each_sign() -> None:
    up = direction_verdict(sessions(0.1, 19), ANIMALS)
    down = direction_verdict(sessions(-0.1, 20), ANIMALS)
    flat = direction_verdict(sessions(0.0, 21, spread=0.2), ANIMALS)
    swapped = direction_verdict(sessions(0.1, 19), ANIMALS, positive="B")
    assert (up.label, down.label, flat.label) == ("A", "B", "inconclusive")
    assert swapped.label == "B"


def test_the_group_rule_is_the_welch_interval() -> None:
    rng = np.random.default_rng(23)
    treated, control = rng.normal(3.0, 1.0, 9), rng.normal(1.0, 0.3, 6)
    verdict = direction_verdict_groups(
        (treated.mean(), control.mean()),
        (treated.std(ddof=1), control.std(ddof=1)),
        (treated.size, control.size),
        alpha=0.05,
    )
    reference = ttest_ind(treated, control, equal_var=False)
    low, high = reference.confidence_interval(0.95)
    assert verdict.intervals["difference"] == pytest.approx((low, high))
    assert verdict.label == "A"
    assert verdict.animals == 15


def test_the_group_rule_reads_both_signs_and_refuses_small_groups() -> None:
    down = direction_verdict_groups((1.0, 3.0), (0.5, 0.5), (8, 8))
    flat = direction_verdict_groups((1.0, 1.1), (2.0, 2.0), (8, 8))
    assert (down.label, flat.label) == ("B", "inconclusive")
    with pytest.raises(ValueError, match="fewer than 3 animals"):
        direction_verdict_groups((1.0, 3.0), (0.5, 0.5), (2, 8))
    with pytest.raises(ValueError, match="standard deviations"):
        direction_verdict_groups((1.0, 3.0), (0.0, 0.0), (8, 8))


def test_edge_cases_are_refused() -> None:
    values = sessions(0.1, 22)
    with pytest.raises(ValueError, match="fewer than 3 animals"):
        direction_verdict(values[:6], ANIMALS[:6])
    with pytest.raises(ValueError, match="one animal label"):
        animal_means(values, ANIMALS[:-1])
    with pytest.raises(ValueError, match="fewer than 3 animals"):
        presence_verdict(np.where(ANIMALS < 2, values, np.nan), values, ANIMALS)
    with pytest.raises(ValueError, match="alpha"):
        direction_verdict(values, ANIMALS, alpha=0.0)
    with pytest.raises(ValueError, match="share"):
        presence_verdict(values, values, ANIMALS, share=0.0)
