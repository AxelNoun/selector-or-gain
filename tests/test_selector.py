"""The selector of model A, held to what Mysore and Knudsen (2012) report.

The targets here are theirs, read in the body of their paper: a switch value
that follows the strength of the reference stimulus, a fall that is confined to
a fifth of the range tested, and a loser that is not driven to zero. The last
one matters most for this project, because it is what the prediction of test 1
rests on.
"""

import numpy as np
import pytest

from selector_or_gain.brainstem.selector import (
    CompetitiveSelector,
    SelectorParameters,
)

#: Range the competitor is swept over, and the reference strengths compared.
#: Both are conventions of this project; see the parameter's own comment.
BOUNDS = (400.0, 800.0)
SPAN = BOUNDS[1] - BOUNDS[0]
REFERENCES = (500.0, 600.0)


def test_the_boundary_follows_the_reference() -> None:
    """Their flexible categorisation: the switch value moves with the reference."""
    selector = CompetitiveSelector()
    ratio = selector.displacement_ratio(REFERENCES, bounds=BOUNDS)
    assert ratio == pytest.approx(0.9564, abs=5e-4)
    assert ratio >= 0.9


def test_without_reciprocal_inhibition_the_boundary_is_frozen() -> None:
    """The failure they report for a feedforward circuit, and why r exists.

    Their measured ratio is 0.03; here it is exactly zero, because the inhibitory
    activity then depends on the competitor alone and nothing in the circuit
    carries the reference strength.
    """
    selector = CompetitiveSelector(SelectorParameters(reciprocal=0.0))
    first = selector.switch_value(REFERENCES[0], bounds=BOUNDS)
    second = selector.switch_value(REFERENCES[1], bounds=BOUNDS)
    assert first == pytest.approx(second, abs=1e-9)
    assert selector.displacement_ratio(REFERENCES, bounds=BOUNDS) == pytest.approx(0.0)


def test_the_ratio_grows_with_reciprocal_inhibition() -> None:
    """One parameter, one property: r is what buys the flexible boundary."""
    ratios = [
        CompetitiveSelector(SelectorParameters(reciprocal=r)).displacement_ratio(
            REFERENCES, bounds=BOUNDS
        )
        for r in (0.0, 0.1, 1.0, 10.0, 26.5)
    ]
    assert ratios == sorted(ratios)
    assert ratios[0] < 0.01 < ratios[-1]


def test_the_fall_is_switch_like() -> None:
    """Confined to a fifth of the range, their criterion for switch-like."""
    width = CompetitiveSelector().transition_width(REFERENCES[0], bounds=BOUNDS)
    assert width / SPAN <= 0.2


def test_the_loser_is_not_driven_to_zero() -> None:
    """Their point capital: the loser's response scales with its own strength.

    A hard winner-take-all would fail this, and so would the one-hot marking the
    repository started from.
    """
    selector = CompetitiveSelector()
    losing = np.array(
        [selector.rates(np.array([v, 700.0]))[0] for v in (410.0, 450.0, 500.0, 550.0)]
    )
    assert np.all(losing > 0.0)
    assert np.all(np.diff(losing) > 0.0)


def test_equal_streams_share_the_selection() -> None:
    selector = CompetitiveSelector()
    for count in (2, 3, 5):
        weights = selector.select(np.full(count, 520.0))
        assert weights == pytest.approx(np.full(count, 1.0 / count))


def test_swapping_the_streams_swaps_the_weights_exactly() -> None:
    """No structural bias towards either stream, to machine precision."""
    selector = CompetitiveSelector()
    forward = selector.select(np.array([500.0, 630.0]))
    backward = selector.select(np.array([630.0, 500.0]))
    assert np.max(np.abs(forward - backward[::-1])) == 0.0


def test_the_weights_sum_to_one_and_rank_the_streams() -> None:
    selector = CompetitiveSelector()
    values = np.array([500.0, 600.0, 550.0])
    weights = selector.select(values)
    assert weights.sum() == pytest.approx(1.0)
    assert selector.winner(values) == 1
    assert np.argsort(weights).tolist() == np.argsort(values).tolist()


def test_the_fixed_point_does_not_depend_on_where_it_starts() -> None:
    """Uniqueness, checked by restarting the sweep from far-apart states."""
    import selector_or_gain.brainstem.selector as module

    selector = CompetitiveSelector()
    values = np.array([500.0, 600.0])
    reference = selector.inhibition(values)
    feedforward = selector.drive(values)
    for start in (0.0, 0.5, 10.0, 1000.0):
        state = np.full_like(feedforward, start)
        for _ in range(module.MAX_ITERATIONS):
            others = state.sum(axis=-1, keepdims=True) - state
            updated = feedforward / (1.0 + selector.p.reciprocal * others)
            if np.max(np.abs(updated - state)) < module.TOLERANCE:
                break
            state = updated
        assert updated == pytest.approx(reference, abs=1e-8)


def test_the_iteration_settles_over_the_whole_working_range() -> None:
    """The default r is well inside the domain where the sweep converges."""
    selector = CompetitiveSelector()
    grid = np.linspace(380.0, 900.0, 24)
    pairs = np.stack(np.meshgrid(grid, grid, indexing="ij"), axis=-1).reshape(-1, 2)
    settled = selector.inhibition(pairs)
    assert np.all(np.isfinite(settled))


def test_a_runaway_reciprocal_term_is_reported_not_hidden() -> None:
    """Far outside the measured domain the sweep must fail loudly."""
    selector = CompetitiveSelector(SelectorParameters(reciprocal=5_000.0))
    # Measured: at this r, 535 of 1600 pairs between 380 and 900 pA oscillate
    # instead of settling, this one among them.
    with pytest.raises(RuntimeError, match="did not settle"):
        selector.inhibition(np.array([380.0, 700.0]))


def test_leading_axes_are_carried_through() -> None:
    """Several trials, or several reference strengths, are solved at once."""
    selector = CompetitiveSelector()
    batch = np.array([[500.0, 600.0], [600.0, 500.0], [520.0, 520.0]])
    weights = selector.select(batch)
    assert weights.shape == (3, 2)
    for row, expected in zip(batch, weights, strict=True):
        assert expected == pytest.approx(selector.select(row))


def test_the_transfer_function_matches_the_cortex() -> None:
    """Rule 1: one formalism. The selector must not drift from equation 22."""
    from selector_or_gain.cortex.model import f_i_excitatory
    from selector_or_gain.cortex.parameters import Parameters

    current = np.array([0.0, 200.0, 400.0, 600.0, 1000.0])
    assert CompetitiveSelector().drive(current) == pytest.approx(
        f_i_excitatory(current, Parameters())
    )


def test_limits() -> None:
    selector = CompetitiveSelector()
    with pytest.raises(ValueError, match="at least one option"):
        selector.inhibition(np.zeros((2, 0)))
    with pytest.raises(ValueError, match="bounds must be increasing"):
        selector.switch_value(500.0, bounds=(800.0, 400.0))
    with pytest.raises(ValueError, match="must differ"):
        selector.displacement_ratio((500.0, 500.0), bounds=BOUNDS)
    with pytest.raises(ValueError, match="cannot be negative"):
        SelectorParameters(reciprocal=-1.0)
    with pytest.raises(ValueError, match="cannot be negative"):
        SelectorParameters(divisive=-1.0)
    # Equation 22 keeps returning a positive rate far below threshold, so the
    # weights stay defined: at -5000 pA it is still 2.2e-95. They only become
    # undefined once the rate underflows to zero, measured from -17000 pA down.
    assert selector.select(np.array([-5_000.0, -5_000.0])) == pytest.approx(
        np.array([0.5, 0.5])
    )
    with pytest.raises(ValueError, match="no option is active"):
        selector.select(np.array([-20_000.0, -20_000.0]))
    # A single option is a degenerate competition, not an error: it takes all.
    assert selector.select(np.array([500.0])) == pytest.approx(np.array([1.0]))


def test_a_profile_that_never_falls_is_reported_as_undefined() -> None:
    """A flat profile has no boundary, and says so instead of inventing one.

    It takes rates that have underflowed to zero to get there. Well below
    threshold the suppression is still real, only vanishingly small: swept from
    100 to 200 pA against a reference of 300 pA the profile does fall, and the
    returned 182.06 pA is a boundary between rates of order 1e-30, with no
    physical meaning. That is a caveat on reading `switch_value` outside the
    working range, not a defect.
    """
    selector = CompetitiveSelector()
    assert np.isnan(selector.switch_value(300.0, bounds=(-100_000.0, -90_000.0)))
    assert selector.switch_value(300.0, bounds=(100.0, 200.0)) == pytest.approx(
        182.063, abs=1e-3
    )


def test_the_divisive_coefficient_is_not_absorbed_by_the_reciprocal_one() -> None:
    """It constrains the circuit in its own right, so the budget is not settled.

    At a quarter of the default no reciprocal strength up to 400 makes the fall
    switch-like, which is why `divisive` cannot be presented as a scale
    convention. See docs/decisions.md, 16b.
    """
    weak = CompetitiveSelector(SelectorParameters(divisive=0.25, reciprocal=400.0))
    assert weak.transition_width(REFERENCES[0], bounds=BOUNDS) / SPAN > 0.2
    strong = CompetitiveSelector(SelectorParameters(divisive=4.0, reciprocal=35.1))
    assert strong.transition_width(REFERENCES[0], bounds=BOUNDS) / SPAN <= 0.2
