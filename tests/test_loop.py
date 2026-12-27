"""The closed loop of model A, and the third parameter of model B."""

from pathlib import Path

import numpy as np
import pytest

from selector_or_gain.brainstem.loop import model_a_current
from selector_or_gain.brainstem.selection import marking_current
from selector_or_gain.brainstem.selector import CompetitiveSelector
from selector_or_gain.brainstem.vigilance import vigilance_gaba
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

HIERARCHY = np.linspace(0.0, 1.0, 40)
AMPLITUDE = 60.0


def currents(first: float, second: float, trials: int = 1) -> np.ndarray:
    """Cortical currents at rest level, with one sensory area carrying a stream."""
    array = np.full((2, trials, 40), 238.0)
    array[0, :, 0] = first
    array[1, :, 0] = second
    return array


def test_nothing_is_sent_below_the_rheobase() -> None:
    """At rest the brainstem of model A leaves the cortex alone."""
    marking = model_a_current(
        currents(238.0, 238.0), HIERARCHY, CompetitiveSelector(), AMPLITUDE
    )
    assert marking.shape == (2, 1, 40)
    assert np.all(marking == 0.0)
    just_below = model_a_current(
        currents(399.0, 390.0), HIERARCHY, CompetitiveSelector(), AMPLITUDE
    )
    assert np.all(just_below == 0.0)


def test_an_engaged_trial_gets_the_selector_weights() -> None:
    selector = CompetitiveSelector()
    marking = model_a_current(currents(460.0, 478.0), HIERARCHY, selector, AMPLITUDE)
    weights = selector.select(np.array([460.0, 478.0]))
    expected = marking_current(HIERARCHY, AMPLITUDE, weights)
    assert marking[:, 0, :] == pytest.approx(expected)
    # Sensory areas are read, never marked.
    assert np.all(marking[:, :, :10] == 0.0)


def test_trials_are_handled_one_by_one() -> None:
    """A silent trial next to an engaged one stays silent."""
    array = currents(238.0, 238.0, trials=3)
    array[:, 1, 0] = (460.0, 478.0)
    array[:, 2, 0] = (478.0, 460.0)
    marking = model_a_current(array, HIERARCHY, CompetitiveSelector(), AMPLITUDE)
    assert np.all(marking[:, 0, :] == 0.0)
    assert marking[1, 1].max() > marking[0, 1].max() > 0.0
    assert marking[:, 2, :] == pytest.approx(marking[::-1, 1, :])


def test_limits() -> None:
    with pytest.raises(ValueError, match="populations, trials, areas"):
        model_a_current(np.ones((2, 40)), HIERARCHY, CompetitiveSelector(), 1.0)


def test_the_gaba_factor_of_model_b() -> None:
    base = Parameters()
    assert vigilance_gaba(base, 1.0) == base
    scaled = vigilance_gaba(base, 1.2)
    assert scaled.g_ei_gaba == pytest.approx(1.2 * base.g_ei_gaba)
    assert scaled.g_ii_gaba == pytest.approx(1.2 * base.g_ii_gaba)
    # Nothing else moves: the rest of the cortex stays the shared one.
    assert vigilance_gaba(scaled, 1.0 / 1.2).g_ee_nmda_local == base.g_ee_nmda_local
    for bad in (-0.1, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="finite and non-negative"):
            vigilance_gaba(base, bad)


def test_a_direct_input_is_selected_without_any_cortical_drive() -> None:
    """Pain in model A: the cortex is at rest, the brainstem still marks."""
    selector = CompetitiveSelector()
    rest = currents(238.0, 238.0)
    assert np.all(model_a_current(rest, HIERARCHY, selector, AMPLITUDE) == 0.0)
    marking = model_a_current(
        rest, HIERARCHY, selector, AMPLITUDE, direct=np.array([300.0, 0.0])
    )
    assert marking[0].max() > 0.99 * AMPLITUDE
    assert marking[1].max() < 0.01 * AMPLITUDE
    # Below the rheobase once added to the resting current, nothing is sent.
    weak = model_a_current(
        rest, HIERARCHY, selector, AMPLITUDE, direct=np.array([100.0, 0.0])
    )
    assert np.all(weak == 0.0)


def test_direct_input_per_trial_and_its_limits() -> None:
    selector = CompetitiveSelector()
    rest = currents(238.0, 238.0, trials=2)
    direct = np.array([[300.0, 0.0], [0.0, 0.0]])  # population 0, first trial only
    marking = model_a_current(rest, HIERARCHY, selector, AMPLITUDE, direct=direct)
    assert marking[0, 0].max() > 0.0
    assert np.all(marking[:, 1] == 0.0)
    with pytest.raises(ValueError, match="direct must be"):
        model_a_current(rest, HIERARCHY, selector, AMPLITUDE, direct=np.zeros(3))


@needs_data
def test_the_gaba_factor_silences_the_cortex() -> None:
    """Measured: ignition survives a factor of 1.1 and is gone from 1.2.

    At 250 pA on one stream, area 9/46d sits at 24.8 Hz with the shared cortex
    and at 0.01 Hz with the GABA_A conductances scaled by 1.5, while the resting
    rate falls from 0.026 to 0.007 Hz. That is how model B describes a GABAergic
    anaesthetic without any stream identity.
    """
    connectivity = load_connectivity(CONNECTIVITY)
    chi = rescale_spine_count(load_spine_counts(SPINES, connectivity.areas))
    rates = {}
    for factor in (1.0, 1.5):
        cortex = Cortex(
            connectivity.areas,
            connectivity.fln,
            connectivity.sln,
            chi,
            vigilance_gaba(Parameters(), factor),
        )
        external = np.zeros((2, 1, len(connectivity.areas)))
        rest = cortex.rest(external, duration=3.0).r_e[0, 0, cortex.index("9/46d")]
        external[0, 0, cortex.index("V1")] = 250.0
        driven = cortex.rest(external, duration=3.0).r_e[0, 0, cortex.index("9/46d")]
        rates[factor] = (rest, driven)
    assert rates[1.0][1] > 15.0 > 1.0 > rates[1.5][1]
    assert rates[1.5][0] < rates[1.0][0]
