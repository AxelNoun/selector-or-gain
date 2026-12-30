from pathlib import Path

import numpy as np
import pytest

from selector_or_gain.brainstem.selection import (
    cortex_under_switch,
    gated_by_switch,
    marking_current,
    selection_current,
)
from selector_or_gain.brainstem.selector import CompetitiveSelector
from selector_or_gain.brainstem.switch import MesopontineSwitch
from selector_or_gain.brainstem.vigilance import vigilance_current
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.parameters import Parameters
from selector_or_gain.cortex.spines import load_spine_counts

DATA = Path(__file__).resolve().parents[1] / "data"
CONNECTIVITY = DATA / "derived/connectivity.npz"
SPINES = DATA / "raw/spine_counts.csv"

needs_data = pytest.mark.skipif(
    not (CONNECTIVITY.exists() and SPINES.exists()), reason="data not available"
)

# Marking amplitude, in pA per population. The usable window was measured over 60
# trials at 250 pA of stimulus (`scripts/preparation/fenetre_amplitude.py`):
# model A detects on 5% of trials at 40 pA, 47% at 50, 88% at 55 and 92% at 60, and
# somewhere between 60 and 70 pA it starts igniting the cortex with no stimulus at
# all. Only below that does the marking select rather than switch the cortex on, and
# the tests below check both ends, since an ignition that owes nothing to the stimulus
# is not a detection. Model B never ignites unaided up to 85 pA, so at 60 pA neither
# model ignites by itself. 55 pA was tried first and failed on one seed out of six,
# detection being only 88% there; at 60 pA the six seeds give 29.4 to 32.6 Hz.
AMPLITUDE = 60.0


def test_both_models_target_the_same_areas():
    """The comparison must isolate the distribution, not the areas reached."""
    hierarchy = np.random.default_rng(0).permutation(40) / 39
    marking = selection_current(hierarchy, 70.0, 0)
    gain = vigilance_current(hierarchy, 70.0)
    np.testing.assert_array_equal(marking[0] > 0, gain > 0)
    assert (marking[1] == 0).all()
    np.testing.assert_allclose(marking[0], gain)


def test_the_amplitude_is_per_population_not_a_shared_budget():
    """Model A sends the same amount per population, so the totals differ.

    Equalising the total instead would give the marked population twice what it
    gets under model B, and the comparison would then be one of dose.
    """
    hierarchy = np.arange(40.0) / 39
    marking = selection_current(hierarchy, 70.0, 0)
    gain = np.stack([vigilance_current(hierarchy, 70.0)] * 2)
    assert marking.sum() == pytest.approx(0.5 * gain.sum())
    assert marking[0].max() == pytest.approx(gain[0].max())


def test_marking_can_name_any_population():
    hierarchy = np.arange(6.0)
    for selected in (0, 1, 2):
        current = selection_current(hierarchy, 5.0, selected, populations=3)
        assert (current[selected] > 0).any()
        assert (np.delete(current, selected, axis=0) == 0).all()


def test_the_switch_gates_the_marking():
    current = selection_current(np.arange(40.0), 70.0, 0)
    gated = gated_by_switch(current, [True, False, True])
    assert gated.shape == (2, 3, 40)
    assert (gated[:, 1] == 0).all()
    np.testing.assert_allclose(gated[:, 0], current)
    np.testing.assert_allclose(gated[:, 2], current)
    assert (gated_by_switch(current, False) == 0).all()


def test_limits():
    hierarchy = np.arange(6.0)
    with pytest.raises(ValueError, match="selected"):
        selection_current(hierarchy, 5.0, 2)
    with pytest.raises(ValueError, match="selected"):
        selection_current(hierarchy, 5.0, -1)
    with pytest.raises(ValueError, match="populations"):
        selection_current(hierarchy, 5.0, 0, populations=0)
    with pytest.raises(ValueError, match="fraction"):
        selection_current(hierarchy, 5.0, 0, fraction=1.5)
    with pytest.raises(ValueError, match="hierarchy"):
        selection_current([0.0, np.nan], 5.0, 0)
    with pytest.raises(ValueError, match="current"):
        gated_by_switch(np.zeros(4), True)
    with pytest.raises(ValueError, match="awake"):
        gated_by_switch(np.zeros((2, 4)), np.zeros((2, 2), dtype=bool))


@needs_data
def test_model_a_selects_where_model_b_cannot():
    """With no noise, the difference is exact rather than statistical.

    An ambiguous stimulus is given to both streams. The cortex is symmetric
    under exchange of its two selective populations, so model B leaves them
    strictly equal; model A breaks the tie. The statistical version of this
    comparison, with noise and two hundred trials per condition, is in the
    scripts of `scripts/preparation/`, not here: it takes minutes and its outcome
    under B is a coin toss, which does not belong in a test suite.
    """
    connectivity = load_connectivity(CONNECTIVITY)
    cortex = Cortex(
        connectivity.areas,
        connectivity.fln,
        connectivity.sln,
        rescale_spine_count(load_spine_counts(SPINES, connectivity.areas)),
    )
    dt, amplitude, intensity = 0.0005, AMPLITUDE, 250.0
    v1, read = cortex.index("V1"), cortex.index("9/46d")
    marking = selection_current(connectivity.hierarchy, amplitude, 0)[:, None, :]
    gain = np.stack([vigilance_current(connectivity.hierarchy, amplitude)] * 2)[
        :, None, :
    ]

    rates = {}
    for label, constant, stimulus_intensity in (
        ("A", marking, intensity),
        ("B", gain, intensity),
        ("A, no stimulus", marking, 0.0),
    ):
        stimulus = constant.copy()
        stimulus[:, :, v1] += stimulus_intensity
        # rest takes one trial, then repeat gives each trial its own noise.
        state = cortex.rest(constant[:, :1], duration=3.0, dt=dt).repeat(1)
        onset, offset, end = round(0.1 / dt), round(0.15 / dt), round(0.9 / dt)
        window = end - round(0.3 / dt)
        total, counted = np.zeros((2, 1)), 0
        for i in range(end):
            # rng None: no noise, so the result is exact.
            state = cortex.step(
                state, stimulus if onset <= i < offset else constant, dt, None
            )
            if i >= window:
                total += state.r_e[:, :, read]
                counted += 1
        rates[label] = (total / counted)[:, 0]

    assert rates["B"][0] == rates["B"][1]  # bit for bit, not approximately
    assert rates["A"][0] > rates["A"][1] + 15.0
    assert rates["A, no stimulus"].max() < 1.0  # A does not ignite unaided either


@needs_data
def test_the_whole_chain_of_model_a():
    """Dose, switch, marking, cortex: the chain model A asserts, end to end.

    The animal starts awake and the dose is then applied, as in an induction; a
    start from rest would land on the sleep branch anywhere inside the bistable
    range, since there the initial state decides the branch.
    """
    connectivity = load_connectivity(CONNECTIVITY)
    cortex = Cortex(
        connectivity.areas,
        connectivity.fln,
        connectivity.sln,
        rescale_spine_count(load_spine_counts(SPINES, connectivity.areas)),
    )
    switch = MesopontineSwitch()
    high = switch.bistability_window()[1]
    trials, dt, amplitude, intensity = 2, 0.0005, AMPLITUDE, 250.0
    v1, read = cortex.index("V1"), cortex.index("9/46d")

    awake_state = switch.settle(np.zeros(trials), duration=1000.0, dt=0.05)
    assert switch.is_awake(awake_state).all()

    rates = {}
    conditions = (
        ("awake", high - 0.5, intensity),
        ("anaesthetised", high + 0.5, intensity),
        ("awake, no stimulus", high - 0.5, 0.0),
    )
    for label, dose, stimulus_intensity in conditions:
        brainstem = switch.settle(
            np.full(trials, dose), state=awake_state, duration=1000.0, dt=0.05
        )
        awake = switch.is_awake(brainstem)
        assert awake.all() if label.startswith("awake") else not awake.any()

        marking = gated_by_switch(
            selection_current(connectivity.hierarchy, amplitude, 0), awake
        )
        stimulus = marking.copy()
        # Ambiguous: both streams, equal strength.
        stimulus[:, :, v1] += stimulus_intensity
        state = cortex.rest(marking[:, :1], duration=3.0, dt=dt).repeat(trials)
        rng = np.random.default_rng(3)
        onset, offset, end = round(0.1 / dt), round(0.15 / dt), round(0.9 / dt)
        window = end - round(0.3 / dt)
        total, counted = np.zeros((2, trials)), 0
        for i in range(end):
            external = stimulus if onset <= i < offset else marking
            state = cortex.step(state, external, dt, rng)
            if i >= window:
                total += state.r_e[:, :, read]
                counted += 1
        rates[label] = total / counted

    marked, other = rates["awake"]
    assert marked.mean() > 15.0  # the marked stream ignites
    assert other.max() < 1.0  # the other one does not
    asleep = rates["anaesthetised"]
    assert asleep.max() < 1.0  # nothing ignites
    assert abs(asleep[0] - asleep[1]).max() < 0.01  # and nothing is selected
    # The ignition must owe something to the stimulus: without one, nothing fires
    # even though the marking is being emitted.
    assert rates["awake, no stimulus"].max() < 1.0


def test_graded_marking_reduces_to_a_single_winner() -> None:
    """One-hot weights must give exactly what `selection_current` gives."""
    hierarchy = np.linspace(0.0, 1.0, 40)
    for selected in (0, 1):
        weights = np.zeros(2)
        weights[selected] = 1.0
        assert marking_current(hierarchy, AMPLITUDE, weights) == pytest.approx(
            selection_current(hierarchy, AMPLITUDE, selected)
        )


def test_graded_marking_splits_the_per_population_amplitude() -> None:
    """Summed over populations the marking is the amplitude, as for one winner.

    So a graded selector sends the winning population *less* than the hard
    winner-take-all does, by its own weight. The sensitivity analysis in
    docs/decisions.md was run with the hard limit and its working point does not
    carry over unchanged.
    """
    hierarchy = np.linspace(0.0, 1.0, 40)
    current = marking_current(hierarchy, AMPLITUDE, np.array([0.7, 0.3]))
    one_winner = selection_current(hierarchy, AMPLITUDE, 0)
    assert current.sum(axis=0) == pytest.approx(one_winner.sum(axis=0))
    assert np.max(current[0]) == pytest.approx(0.7 * AMPLITUDE)
    assert np.max(current[1]) == pytest.approx(0.3 * AMPLITUDE)


def test_the_selector_feeds_the_marking() -> None:
    """The chain of model A, from two stream strengths to a cortical current."""
    hierarchy = np.linspace(0.0, 1.0, 40)
    weights = CompetitiveSelector().select(np.array([500.0, 630.0]))
    current = marking_current(hierarchy, AMPLITUDE, weights)
    assert current.shape == (2, 40)
    # The selected stream gets the larger share, and the other is not zeroed.
    assert np.max(current[1]) > np.max(current[0]) > 0.0


def test_graded_marking_limits() -> None:
    hierarchy = np.linspace(0.0, 1.0, 40)
    with pytest.raises(ValueError, match="one entry per population"):
        marking_current(hierarchy, AMPLITUDE, np.zeros((2, 2)))
    with pytest.raises(ValueError, match="at least one population"):
        marking_current(hierarchy, AMPLITUDE, np.zeros(0))
    with pytest.raises(ValueError, match="cannot be negative"):
        marking_current(hierarchy, AMPLITUDE, np.array([1.2, -0.2]))


def test_a_graded_selector_collapses_onto_model_b_for_equal_streams() -> None:
    """The limit that bounds what the comparison can show.

    When the two streams are exactly equivalent the selector splits the marking
    evenly, so model A's current is flat across populations, which is the shape
    of model B's. The two are then the same current up to one factor on the
    amplitude, and the amplitude is a free parameter of both models, so no
    measurement can separate them there. A discriminating test therefore needs
    streams of *unequal* strength; see docs/decisions.md.
    """
    hierarchy = np.linspace(0.0, 1.0, 40)
    amplitude = 60.0
    graded = marking_current(hierarchy, 2.0 * amplitude, np.array([0.5, 0.5]))
    vigilance = np.repeat(vigilance_current(hierarchy, amplitude)[None, :], 2, axis=0)
    assert np.max(np.abs(graded - vigilance)) == 0.0


def test_variant_a_prime_touches_the_cortex_only_on_the_sleep_branch() -> None:
    shared = Parameters()
    assert cortex_under_switch(shared, True, 1.5) is shared
    asleep = cortex_under_switch(shared, False, 1.5)
    assert asleep.g_ei_gaba == pytest.approx(1.5 * shared.g_ei_gaba)
    assert asleep.g_ii_gaba == pytest.approx(1.5 * shared.g_ii_gaba)
    # A factor of one makes the variant collapse onto model A as specified.
    assert cortex_under_switch(shared, False, 1.0) == shared
    with pytest.raises(ValueError, match="single boolean"):
        cortex_under_switch(shared, np.array([True, False]), 1.5)
    with pytest.raises(ValueError, match="finite and non-negative"):
        cortex_under_switch(shared, False, -1.0)
