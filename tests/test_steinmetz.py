import numpy as np
import pytest

from selector_or_gain.analysis import steinmetz as sz


def write_session(root, *, n_good=14, misses=((1.0, 0.0),) * 6 + ((0.0, 0.5),) * 6):
    folder = root / "Mouse" / "2017-01-01" / "001" / "alf"
    folder.mkdir(parents=True)
    # Trial 0 is a response, trial 1 a miss with a flinch, then clean misses.
    contrasts = [(1.0, 0.0), (1.0, 0.0), *misses]
    onsets = 10.0 * np.arange(1, len(contrasts) + 1)
    choice = np.zeros(len(contrasts))
    choice[0] = 1.0
    regions = ["MRN"] * 20 + ["VISp"] * 20
    (folder / "channels.brainLocation.tsv").write_text(
        "ccf_ap\tccf_dv\tccf_lr\tallen_ontology\n"
        + "".join(f"0\t0\t0\t{r}\n" for r in regions)
    )
    peak = np.r_[np.arange(1, n_good + 1), np.arange(21, 21 + n_good), 40]
    annotation = np.r_[np.full(2 * n_good, 2.0), 1.0]
    spikes = np.concatenate([onsets + 0.1 for _ in peak])
    arrays = {
        "channels.probe": np.repeat([0, 1], 20),
        "clusters.peakChannel": peak,
        "clusters.probes": (peak > 20).astype(float),
        "clusters._phy_annotation": annotation,
        "trials.visualStim_times": onsets,
        "trials.visualStim_contrastLeft": np.array([c[0] for c in contrasts]),
        "trials.visualStim_contrastRight": np.array([c[1] for c in contrasts]),
        "trials.response_choice": choice,
        "trials.included": np.ones(len(contrasts), dtype=bool),
        "wheelMoves.intervals": np.array([[10.2, 10.5], [20.3, 20.35]]),
        "wheelMoves.type": np.array([1.0, 0.0]),
        "spikes.times": spikes,
        "spikes.clusters": np.repeat(np.arange(peak.size), onsets.size),
        "eye.area": np.arange(1500.0),
        "eye.timestamps": np.array([[0.0, 0.0], [1499.0, 149.9]]),
    }
    for name, values in arrays.items():
        np.save(
            folder / f"{name}.npy",
            np.asarray(values).reshape(-1, 1 if values.ndim == 1 else 2),
        )
    return folder


def test_missed_trials_need_no_response_and_no_movement(tmp_path):
    session = sz.load_session(write_session(tmp_path))
    kept = sz.missed(session)
    assert kept.tolist() == [False, False] + [True] * 12
    assert session.animal == "Mouse" and session.date == "2017-01-01"


def test_multi_unit_clusters_and_thin_regions_do_not_count(tmp_path):
    session = sz.load_session(write_session(tmp_path))
    assert sz.region_counts(session) == {"MRN": 14, "VISp": 14}
    assert sz.enters(session)
    thin = sz.load_session(write_session(tmp_path / "thin", n_good=12))
    assert not sz.enters(thin)


def test_a_session_needs_five_missed_trials_on_each_side(tmp_path):
    lopsided = ((1.0, 0.0),) * 9 + ((0.0, 0.5),) * 4
    session = sz.load_session(write_session(tmp_path, misses=lopsided))
    assert int(sz.missed(session).sum()) == 13
    assert not sz.enters(session)


def test_a_peak_channel_outside_its_probe_is_refused(tmp_path):
    folder = write_session(tmp_path)
    probes = np.load(folder / "clusters.probes.npy")
    np.save(folder / "clusters.probes.npy", 1 - probes)
    with pytest.raises(ValueError, match="outside its probe"):
        sz.load_session(folder)


def test_detected_trials_and_spike_counts(tmp_path):
    session = sz.load_session(write_session(tmp_path))
    assert sz.detected(session).tolist() == [True] + [False] * 13
    counts = sz.spike_counts(session, "MRN", sz.missed(session), (0.0, 0.2))
    assert counts.shape == (12, 14) and np.all(counts == 1)
    assert not sz.spike_counts(session, "MRN", sz.missed(session), (-0.2, 0.0)).any()


def test_turn_latency_and_windows_of_unequal_length(tmp_path):
    session = sz.load_session(write_session(tmp_path))
    latency = sz.turn_latency(session)
    # The flinch of trial 1 begins in the window too: any movement counts.
    assert latency[:2] == pytest.approx([0.2, 0.3]) and np.all(np.isinf(latency[2:]))
    kept = sz.missed(session)
    stop = np.r_[np.full(6, 0.05), np.full(6, 0.2)]
    counts = sz.spike_counts(session, "MRN", kept, (0.0, stop))
    assert not counts[:6].any() and np.all(counts[6:] == 1)


def test_pupil_area_is_the_mean_of_the_samples_in_the_window(tmp_path):
    session = sz.load_session(write_session(tmp_path))
    # One sample every 0.1 s whose value is its index: 9.8 and 9.9 s for trial 0.
    area = sz.pupil_area(session, np.arange(14) < 2, (-0.2, 0.0))
    assert area == pytest.approx([98.5, 198.5])
    with pytest.raises(ValueError, match="no eye sample"):
        sz.pupil_area(session, np.arange(14) < 2, (0.01, 0.02))
