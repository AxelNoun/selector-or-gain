"""Reading of trials, of their activity and of the held-out shares of test 5."""

import numpy as np
import pytest

from selector_or_gain.analysis import cospine

TR = 2.68
VOLUMES = 230


def _trials(count: int = 15) -> cospine.Trials:
    onsets = 10.0 + 39.0 * np.arange(count)
    return cospine.Trials(
        onsets,
        np.full(count, 4.0),
        np.arange(count, dtype=float),
        onsets + 17.5,
        np.full(count, 11.0),
    )


def test_events_are_read_by_type(tmp_path):
    table = tmp_path / "events.tsv"
    table.write_text(
        "onset\tduration\ttrial_type\tUpR\tPR\n"
        "10.5\t4\tpain\t6.0\t7.0\n"
        "27.5\t11\trating\tn/a\tn/a\n"
        "49.0\t4\tpain\t5.0\t3.0\n",
        encoding="utf-8",
    )
    trials = cospine.read_trials(table)
    assert trials.onsets.tolist() == [10.5, 49.0]
    assert trials.ratings.tolist() == [7.0, 3.0]
    assert trials.rating_onsets.tolist() == [27.5]
    assert trials.rating_durations.tolist() == [11.0]


def test_activity_of_each_trial_is_recovered():
    trials = _trials()
    matrix = cospine.design(trials, VOLUMES, TR)
    amplitude = np.linspace(0.5, 2.0, trials.onsets.size)
    drift = 0.3 * np.cos(np.pi * (np.arange(VOLUMES) + 0.5) / VOLUMES)
    percent = matrix[:, : amplitude.size] @ amplitude + 0.7 * matrix[:, 15] + drift
    series = 800.0 * (1 + percent / 100)
    found = cospine.trial_activity(series, matrix, amplitude.size)
    # The mean of the series is not exactly the baseline, hence the tolerance.
    assert found == pytest.approx(amplitude, rel=5e-3)


def test_the_response_peaks_after_the_stimulus():
    trials = _trials(1)
    column = cospine.design(trials, VOLUMES, TR)[:, 0]
    peak = (np.argmax(column) + 0.5) * TR - trials.onsets[0]
    assert 5.0 < peak < 10.0


def _participants(seed: int, source: str):
    """Ratings that follow one of two sources, the other being noise."""
    rng = np.random.default_rng(seed)
    ratings, brainstem, cortex = [], [], []
    for _ in range(12):
        stem = rng.normal(size=15)
        cort = rng.normal(size=(15, 2))
        driver = stem if source == "brainstem" else cort[:, 0]
        ratings.append(driver + 0.3 * rng.normal(size=15))
        brainstem.append(stem)
        cortex.append(cort)
    return ratings, brainstem, cortex


def test_the_share_goes_to_the_source_of_the_ratings():
    stem, cort = cospine.held_out_shares(*_participants(1, "brainstem"))
    assert stem.mean() > 0.5
    assert abs(cort.mean()) < 0.1
    stem, cort = cospine.held_out_shares(*_participants(2, "cortex"))
    assert cort.mean() > 0.5
    assert abs(stem.mean()) < 0.1


def test_a_covariate_takes_the_share_it_explains():
    ratings, brainstem, cortex = _participants(3, "brainstem")
    stem, _ = cospine.held_out_shares(ratings, brainstem, cortex, brainstem)
    assert abs(stem.mean()) < 1e-9


def test_a_region_is_carried_through_a_known_shift():
    nib = pytest.importorskip("nibabel")
    pytest.importorskip("dipy")
    from dipy.align.imwarp import DiffeomorphicMap

    shape = (24, 24, 24)
    identity = DiffeomorphicMap(
        3, np.array(shape, dtype=np.int32), disp_grid2world=np.eye(4)
    )
    identity.forward = np.zeros((*shape, 3), dtype=np.float32)
    identity.backward = np.zeros((*shape, 3), dtype=np.float32)
    block = np.zeros(shape, np.uint8)
    block[8:12, 10:14, 12:16] = 1
    # A point of the functional image sits 2, 0 and -4 voxels further in the
    # anatomical image, so the block is found that much earlier in the former.
    rigid = np.eye(4)
    rigid[:3, 3] = (2.0, 0.0, -4.0)
    found = cospine.region_in_image(
        nib.Nifti1Image(block, np.eye(4)), identity, rigid, shape, np.eye(4)
    )
    expected = np.zeros(shape, bool)
    expected[6:10, 10:14, 16:20] = True
    assert np.array_equal(found, expected)
