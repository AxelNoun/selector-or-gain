"""The ascending limb, and the window in which model A has anything to add.

The measurements quoted here were taken by `voie_montante.py` in the preparation
folder, which prints the whole table; the two cases kept here are the ones that
carry the argument, and they are recomputed rather than asserted from the text.
"""

from pathlib import Path

import numpy as np
import pytest

from selector_or_gain.brainstem.ascending import sensory_mask, stream_strength
from selector_or_gain.brainstem.selection import marking_current
from selector_or_gain.brainstem.selector import CompetitiveSelector
from selector_or_gain.brainstem.vigilance import vigilance_current
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts

DATA = Path(__file__).resolve().parents[1] / "data"
CONNECTIVITY = DATA / "derived/connectivity.npz"
SPINES = DATA / "raw/spine_counts.csv"

needs_data = pytest.mark.skipif(
    not (CONNECTIVITY.exists() and SPINES.exists()), reason="data not available"
)

AMPLITUDE = 60.0


def test_the_two_masks_partition_the_cortex() -> None:
    """What the brainstem reads and what it marks must not overlap."""
    hierarchy = np.linspace(0.0, 1.0, 40)
    read = sensory_mask(hierarchy)
    marked = vigilance_current(hierarchy, 1.0) > 0
    assert read.sum() == 10
    assert marked.sum() == 30
    assert not (read & marked).any()
    assert (read | marked).all()


def test_the_strength_drops_the_area_axis() -> None:
    hierarchy = np.linspace(0.0, 1.0, 40)
    assert stream_strength(np.ones((2, 40)), hierarchy).shape == (2,)
    assert stream_strength(np.ones((2, 7, 40)), hierarchy).shape == (2, 7)


def test_the_maximum_and_the_mean_differ_on_a_localised_stimulus() -> None:
    """Why the readout is not a detail: averaging dilutes one strong area."""
    hierarchy = np.linspace(0.0, 1.0, 40)
    currents = np.full((2, 40), 238.0)
    currents[0, 0] = 858.0
    assert stream_strength(currents, hierarchy, readout="max")[0] == 858.0
    averaged = stream_strength(currents, hierarchy, readout="mean")[0]
    assert averaged == pytest.approx(238.0 + (858.0 - 238.0) / 10)
    assert averaged < 400.0 < 858.0


def test_limits() -> None:
    hierarchy = np.linspace(0.0, 1.0, 40)
    with pytest.raises(ValueError, match="one-dimensional"):
        sensory_mask(np.zeros((2, 2)))
    with pytest.raises(ValueError, match="between zero and one"):
        sensory_mask(hierarchy, fraction=1.5)
    with pytest.raises(ValueError, match="population and an area axis"):
        stream_strength(np.ones(40), hierarchy)
    with pytest.raises(ValueError, match="either max or mean"):
        stream_strength(np.ones((2, 40)), hierarchy, readout="median")
    with pytest.raises(ValueError, match="disagree on the number of areas"):
        stream_strength(np.ones((2, 12)), hierarchy)
    with pytest.raises(ValueError, match="hierarchy is empty"):
        sensory_mask(np.array([]))
    # The quantile is inclusive, so the mask never empties: at fraction one it
    # keeps the single lowest area, and at zero it keeps every area.
    assert sensory_mask(hierarchy, fraction=1.0).sum() == 1
    assert sensory_mask(hierarchy, fraction=0.0).sum() == 40


@needs_data
def test_the_brainstem_is_mute_until_the_cortex_is_engaged() -> None:
    """At rest the cortical current sits below the threshold of equation 22.

    So model A says nothing is selected when nothing is presented, and that
    follows from parameters the two models share, not from tuning.
    """
    connectivity = load_connectivity(CONNECTIVITY)
    cortex = Cortex(
        connectivity.areas,
        connectivity.fln,
        connectivity.sln,
        rescale_spine_count(load_spine_counts(SPINES, connectivity.areas)),
    )
    zero = np.zeros((2, 1, len(connectivity.areas)))
    currents, _ = cortex.currents(cortex.rest(zero, duration=3.0), zero)
    strength = stream_strength(currents[:, 0, :], connectivity.hierarchy)
    assert np.all(strength < 400.0)
    assert strength.max() == pytest.approx(238.4, abs=0.5)
    # Not zero, but three orders of magnitude under the 27 Hz the same circuit
    # reaches once a stimulus engages the cortex.
    assert CompetitiveSelector().rates(strength).max() == pytest.approx(
        0.026, abs=0.002
    )


@needs_data
def test_the_window_where_the_brainstem_decides_before_the_cortex() -> None:
    """The discriminating regime, and the one the preprint has to point at.

    At 130 pA on both streams with a 1 pA difference, the cortex has not resolved
    anything: averaged over the sensory areas the two populations stay within
    20 pA of each other. The selector is nonetheless active, and turns that 1 pA
    into an asymmetry of marking of about 34 pA, where model B gives exactly
    zero. Above 140 pA the cortex resolves the competition by itself and the
    brainstem only copies it, which is why the window matters.
    """
    connectivity = load_connectivity(CONNECTIVITY)
    cortex = Cortex(
        connectivity.areas,
        connectivity.fln,
        connectivity.sln,
        rescale_spine_count(load_spine_counts(SPINES, connectivity.areas)),
    )
    n = len(connectivity.areas)
    v1 = cortex.index("V1")
    external = np.zeros((2, 1, n))
    external[0, 0, v1] = 130.0
    external[1, 0, v1] = 131.0
    currents, _ = cortex.currents(cortex.rest(external, duration=3.0), external)

    averaged = stream_strength(
        currents[:, 0, :], connectivity.hierarchy, readout="mean"
    )
    assert abs(averaged[1] - averaged[0]) < 50.0, "the cortex must not have decided yet"

    strength = stream_strength(currents[:, 0, :], connectivity.hierarchy)
    assert strength.max() > 400.0, "the selector must be active here"
    weights = CompetitiveSelector().select(strength)
    marking = marking_current(connectivity.hierarchy, AMPLITUDE, weights).max(axis=1)
    asymmetry = abs(marking[1] - marking[0])
    assert asymmetry == pytest.approx(33.6, abs=1.0)

    # Model B, computed rather than assumed: flat across populations.
    gain = np.repeat(
        vigilance_current(connectivity.hierarchy, AMPLITUDE)[None, :], 2, axis=0
    ).max(axis=1)
    assert abs(gain[1] - gain[0]) == 0.0
