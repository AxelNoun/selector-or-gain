"""Detection task. The regression tests need files that are not redistributed.

They are skipped when data/derived/connectivity.npz or data/raw/spine_counts.csv is
missing, which is the case in continuous integration.
"""

from pathlib import Path

import numpy as np
import pytest
from scipy.stats import binomtest

from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex, Parameters
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts
from selector_or_gain.tasks.detection import DetectionTask, late_activity, simulate

DATA = Path(__file__).resolve().parents[1] / "data"
CONNECTIVITY = DATA / "derived/connectivity.npz"
SPINES = DATA / "raw/spine_counts.csv"
TASK = DetectionTask()
RECORD = ("V1", "9/46d")

needs_data = pytest.mark.skipif(
    not (CONNECTIVITY.exists() and SPINES.exists()), reason="data not available"
)


def small_cortex():
    return Cortex(
        RECORD,
        np.array([[0, 0.1], [0.1, 0]]),
        np.array([[np.nan, 0.1], [0.9, np.nan]]),
        np.array([0.0, 1.0]),
    )


def test_trials_are_reproducible_and_seed_dependent():
    task = DetectionTask(baseline=0.01, after_onset=0.1, hit_window=0.05)
    first, same, other = (
        simulate(small_cortex(), task, 250, 3, seed).r_e for seed in (1, 1, 2)
    )
    np.testing.assert_array_equal(first, same)
    assert not np.array_equal(first, other)


def test_stimulus_reaches_only_e1_of_v1_and_only_after_onset():
    task = DetectionTask(baseline=0.02, after_onset=0.05, hit_window=0.05)
    with_stimulus = simulate(small_cortex(), task, 250, 1, 1)
    without = simulate(small_cortex(), task, 0, 1, 1)
    before = with_stimulus.time <= 0
    np.testing.assert_array_equal(with_stimulus.r_e[before], without.r_e[before])
    difference = np.abs(with_stimulus.r_e - without.r_e).max(axis=0)[:, 0]
    assert difference[0, 0] > 10
    assert difference[1, 0] < 1


def test_late_window():
    task = DetectionTask(baseline=0.0, after_onset=0.1, hit_window=0.05)
    recording = simulate(small_cortex(), task, 0, 2, 1)
    recording.r_e[:] = 0
    recording.r_e[recording.time > 0.05 + 1e-9, 0, 1, 1] = 40
    np.testing.assert_allclose(late_activity(recording, RECORD, task), [0, 40])


def test_invalid_task_is_rejected():
    with pytest.raises(ValueError, match="n_trials"):
        simulate(small_cortex(), TASK, 0, 0, 1)
    task = DetectionTask(baseline=0.0, after_onset=0.01, hit_window=0.05)
    recording = simulate(small_cortex(), task, 0, 1, 1)
    with pytest.raises(ValueError, match="window"):
        late_activity(recording, RECORD, task)


def cortex_40(**parameters):
    c = load_connectivity(CONNECTIVITY)
    chi = rescale_spine_count(load_spine_counts(SPINES, c.areas))
    return Cortex(c.areas, c.fln, c.sln, chi, Parameters(**parameters))


@needs_data
@pytest.mark.parametrize(
    ("intensity", "reference_rate"), [(0, 0.0), (200, 0.09), (250, 0.575)]
)
def test_detection_rate_regression(intensity, reference_rate):
    """Reference rates: scripts/figure_detection_curve.py, 400 trials, seed 1."""
    recording = simulate(cortex_40(), TASK, intensity, 80, 11)
    late = late_activity(recording, RECORD, TASK)
    hits = int((late > TASK.hit_threshold).sum())
    assert binomtest(hits, 80, reference_rate).pvalue > 0.001
    assert not np.any((late > 5) & (late < 25))
    assert recording.r_e[-1, 0, :, 0].max() < 1


@needs_data
def test_printed_inhibitory_coupling_ignites_v1():
    cortex = cortex_40(g_i_nmda=10.5, g_i_ampa=105.0)
    recording = simulate(cortex, TASK, 400, 4, 11)
    assert recording.r_e[-1, 0, :, 0].min() > 25
