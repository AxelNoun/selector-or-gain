import numpy as np
import pytest

from selector_or_gain.analysis import decoding, ibl


def trials(delay, left, right, feedback):
    onset = np.arange(len(delay), dtype=float) * 10.0
    return {
        "stimOn_times": onset,
        "firstMovement_times": onset + np.array(delay, dtype=float),
        "contrastLeft": np.array(left, dtype=float),
        "contrastRight": np.array(right, dtype=float),
        "feedbackType": np.array(feedback, dtype=float),
    }


def test_layers_of_primary_visual_cortex_are_merged_and_neighbours_kept_apart():
    assert ibl.region_of("VISp2/3") == "VISp"
    assert ibl.region_of("VISp6b") == "VISp"
    assert ibl.region_of("VISpm5") == "VISpm5"
    assert ibl.region_of("MRN") == "MRN"


def test_detected_needs_a_visible_stimulus_a_correct_turn_and_a_late_movement():
    nan = np.nan
    t = trials(
        delay=[0.05, 0.10, 0.125, 0.5, 0.5, 0.5, 2.5, nan],
        left=[1, 1, 1, nan, 0, 1, 1, 1],
        right=[nan, nan, nan, 0.25, nan, nan, nan, nan],
        feedback=[1, 1, 1, 1, 1, -1, 1, 1],
    )
    assert ibl.analysed(t).tolist() == [
        False,
        True,
        True,
        True,
        True,
        True,
        False,
        False,
    ]
    assert ibl.detected(t).tolist() == [
        False,
        False,
        True,
        True,
        False,
        False,
        False,
        False,
    ]
    assert ibl.right_side(t).tolist() == [0, 0, 0, 1, 0, 0, 0, 0]


def test_pseudo_session_follows_the_published_block_structure():
    rng = np.random.default_rng(0)
    sides = np.array([ibl.pseudo_sides(600, rng) for _ in range(400)])
    assert sides.shape == (400, 600)
    assert set(np.unique(sides)) == {0, 1}
    # First 90 trials unbiased; afterwards a session leans to one side at a
    # time, by 0.8 against 0.2, so single trials are far from 0.5 within a
    # session but balanced across sessions.
    assert abs(sides[:, : ibl.UNBIASED_TRIALS].mean() - 0.5) < 0.02
    assert abs(sides[:, ibl.UNBIASED_TRIALS :].mean() - 0.5) < 0.03
    first_block = sides[:, ibl.UNBIASED_TRIALS : ibl.UNBIASED_TRIALS + 20].mean(axis=1)
    assert np.mean(np.abs(first_block - 0.5) > 0.15) > 0.8


def test_pseudo_session_is_reproducible():
    one = ibl.pseudo_sides(500, np.random.default_rng(3))
    two = ibl.pseudo_sides(500, np.random.default_rng(3))
    assert np.array_equal(one, two)


def test_null_sides_redraws_a_session_with_too_few_trials_on_one_side():
    kept = np.zeros(400, dtype=bool)
    kept[100:112] = True
    null, redrawn = ibl.null_sides(400, kept, 50, np.random.default_rng(1), floor=5)
    assert null.shape == (50, 12)
    assert redrawn > 0
    assert np.all(null.sum(axis=1) >= 5) and np.all((1 - null).sum(axis=1) >= 5)


def test_window_counts_counts_the_spikes_of_each_cluster_after_each_onset():
    times = np.array([0.99, 1.0, 1.05, 1.124, 1.125, 5.01, 5.02, 5.2])
    clusters = np.array([3, 3, 7, 3, 3, 7, 7, 7])
    counts = ibl.window_counts(
        times, clusters, np.array([7, 3]), np.array([1.0, 5.0, np.nan])
    )
    assert counts.tolist() == [[1, 2], [2, 0], [0, 0]]


def test_pupil_before_averages_the_valid_frames_of_the_window():
    times = np.array([0.7, 0.85, 0.9, 0.95, 1.0, 4.9])
    diameter = np.array([9.0, 2.0, np.nan, 4.0, 50.0, np.nan])
    pupil, frames = ibl.pupil_before(times, diameter, np.array([1.0, 5.0, np.nan]))
    assert pupil[0] == pytest.approx(3.0)
    assert np.isnan(pupil[1:]).all()
    assert frames.tolist() == [2, 0, 0]


def test_score_against_pseudo_labels_is_near_zero_without_signal_and_high_with_it(
    monkeypatch,
):
    # Fewer runs than the frozen ten: the test checks the arithmetic of the
    # score, and each run is a full nested cross-validation.
    monkeypatch.setattr(decoding, "RUNS", 2)
    rng = np.random.default_rng(0)
    y = np.repeat([0, 1], 30)
    null = np.array([rng.permutation(y) for _ in range(4)])
    noise = rng.normal(size=(60, 4))
    signal = noise + 3.0 * y[:, None]
    blind, _, _ = decoding.corrected_score_against(noise, y, null)
    seen, raw, mean_null = decoding.corrected_score_against(signal, y, null)
    assert abs(blind) < 0.25
    assert seen > 0.3 and raw > 0.9
    assert seen == pytest.approx(raw - mean_null)


def test_score_against_rejects_null_labels_of_another_length():
    with pytest.raises(ValueError):
        decoding.corrected_score_against(
            np.zeros((10, 2)), np.zeros(10), np.zeros((3, 9))
        )
