"""Inclusion rules of tests 1 and 2 on the data of Steinmetz et al. (2019).

The rules are those frozen in `predictions/test-1-brainstem-specificity.md`.
Thresholds are the ones the article states for its own analyses; file formats
follow the data-files page of the authors' repository.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

GOOD_ANNOTATION = 2
MIN_TRIAL_RATE = 0.1  # Hz, from stimulus onset to RATE_WINDOW after
RATE_WINDOW = 0.4  # s
MIN_UNITS = 13
STILL_WINDOW = (-0.05, 0.4)  # s around stimulus onset
MOVE_WINDOW = (0.125, 0.4)  # s, onset of the turn on a detected trial
MIN_MISSED = 12
MIN_MISSED_PER_SIDE = 5
TEGMENTUM = "MRN"
CONTROL = "VISp"


@dataclass(frozen=True)
class Session:
    animal: str
    date: str
    stimulus_times: np.ndarray
    contrast_left: np.ndarray
    contrast_right: np.ndarray
    choice: np.ndarray
    engaged: np.ndarray
    move_intervals: np.ndarray
    move_types: np.ndarray
    spike_times: np.ndarray
    spike_clusters: np.ndarray
    cluster_annotation: np.ndarray
    cluster_region: np.ndarray
    eye_times: np.ndarray
    eye_area: np.ndarray


def load_session(folder: Path) -> Session:
    """Read one session folder (`<animal>/<date>/001/alf`)."""

    def read(name: str) -> np.ndarray:
        return np.load(folder / f"{name}.npy").squeeze()

    locations = (folder / "channels.brainLocation.tsv").read_text().splitlines()
    column = locations[0].split("\t").index("allen_ontology")
    channel_region = np.array([line.split("\t")[column] for line in locations[1:]])
    peak = read("clusters.peakChannel").astype(int)
    if peak.min() < 1 or peak.max() > channel_region.size:
        raise ValueError(f"{folder}: peak channels are not 1-indexed rows")
    # Peak channels are 1-indexed rows of the channel table, all probes stacked;
    # the probe of each row is checked against the probe of the cluster below.
    probe = read("channels.probe").astype(int)
    cluster_probe = read("clusters.probes").astype(int)
    rows = peak - 1
    # Eye timestamps are (sample, time) pairs, every sample or the two ends only.
    eye_area = read("eye.area")
    stamps = np.load(folder / "eye.timestamps.npy").reshape(-1, 2)
    eye_times = np.interp(np.arange(eye_area.size), stamps[:, 0], stamps[:, 1])
    if np.any(probe[rows] != cluster_probe):
        raise ValueError(f"{folder}: a peak channel falls outside its probe")
    return Session(
        animal=folder.parents[2].name,
        date=folder.parents[1].name,
        stimulus_times=read("trials.visualStim_times"),
        contrast_left=read("trials.visualStim_contrastLeft"),
        contrast_right=read("trials.visualStim_contrastRight"),
        choice=read("trials.response_choice"),
        engaged=read("trials.included").astype(bool),
        move_intervals=read("wheelMoves.intervals").reshape(-1, 2),
        move_types=np.atleast_1d(read("wheelMoves.type")),
        spike_times=read("spikes.times"),
        spike_clusters=read("spikes.clusters").astype(int),
        cluster_annotation=read("clusters._phy_annotation"),
        cluster_region=channel_region[rows],
        eye_times=eye_times,
        eye_area=eye_area,
    )


def still(session: Session) -> np.ndarray:
    """Trials with no wheel movement of any kind in STILL_WINDOW."""
    start = session.stimulus_times + STILL_WINDOW[0]
    stop = session.stimulus_times + STILL_WINDOW[1]
    begins, ends = session.move_intervals.T
    overlap = (begins[None, :] < stop[:, None]) & (ends[None, :] > start[:, None])
    return ~overlap.any(axis=1)


def one_sided(session: Session) -> np.ndarray:
    return (session.contrast_left > 0) != (session.contrast_right > 0)


def missed(
    session: Session, *, engaged_only: bool = True, no_response: bool = True
) -> np.ndarray:
    """One-sided trials with no movement in STILL_WINDOW.

    `no_response` also asks that no choice was registered later in the trial.
    The frozen rule states stillness only; both readings are reported.
    """
    keep = one_sided(session) & still(session)
    if no_response:
        keep &= session.choice == 0
    return keep & session.engaged if engaged_only else keep


def detected(session: Session) -> np.ndarray:
    """One-sided trials whose first movement is a turn begun in MOVE_WINDOW."""
    onsets = session.stimulus_times
    begins, ends = session.move_intervals.T
    turn = session.move_types > 0
    early = (begins[None, :] < onsets[:, None] + MOVE_WINDOW[0]) & (
        ends[None, :] > onsets[:, None] + STILL_WINDOW[0]
    )
    inside = (begins[None, :] >= onsets[:, None] + MOVE_WINDOW[0]) & (
        begins[None, :] < onsets[:, None] + MOVE_WINDOW[1]
    )
    first = np.where(inside, begins[None, :], np.inf).argmin(axis=1)
    keep = inside.any(axis=1) & turn[first] & ~early.any(axis=1)
    return keep & one_sided(session) & session.engaged


def pupil_area(
    session: Session, trials: np.ndarray, window: tuple[float, float]
) -> np.ndarray:
    """Mean pupil area per trial, in `window` around stimulus onset."""
    onsets = session.stimulus_times[trials]
    first = np.searchsorted(session.eye_times, onsets + window[0])
    last = np.searchsorted(session.eye_times, onsets + window[1])
    if np.any(last <= first):
        raise ValueError("a trial has no eye sample in the window")
    total = np.concatenate([[0.0], np.cumsum(session.eye_area)])
    return (total[last] - total[first]) / (last - first)


def turn_latency(session: Session) -> np.ndarray:
    """Onset of the first movement begun in MOVE_WINDOW, in s after the stimulus.

    Infinite when no movement begins in the window.
    """
    delay = session.move_intervals[:, 0][None, :] - session.stimulus_times[:, None]
    inside = (delay >= MOVE_WINDOW[0]) & (delay < MOVE_WINDOW[1])
    return np.where(inside, delay, np.inf).min(axis=1)


def spike_counts(
    session: Session,
    region: str,
    trials: np.ndarray,
    window: tuple[float | np.ndarray, float | np.ndarray],
) -> np.ndarray:
    """Spikes per trial and per neuron of `region`, in `window` around onset.

    A bound of `window` may be an array with one value per kept trial.
    """
    units = np.flatnonzero(neurons(session) & (session.cluster_region == region))
    column = np.full(session.cluster_region.size, -1)
    column[units] = np.arange(units.size)
    mine = column[session.spike_clusters] >= 0
    times, columns = session.spike_times[mine], column[session.spike_clusters[mine]]
    order = np.argsort(times)
    times, columns = times[order], columns[order]
    onsets = session.stimulus_times[trials]
    counts = np.zeros((onsets.size, units.size))
    first = np.searchsorted(times, onsets + window[0])
    last = np.searchsorted(times, onsets + window[1])
    for row, (a, b) in enumerate(zip(first, last, strict=True)):
        counts[row] = np.bincount(columns[a:b], minlength=units.size)
    return counts


def neurons(session: Session) -> np.ndarray:
    """Clusters passing the article's criteria, before the count per region."""
    onsets = session.stimulus_times
    order = np.argsort(session.spike_times)
    times = session.spike_times[order]
    inside = np.zeros(times.size, dtype=bool)
    first = np.searchsorted(times, onsets)
    last = np.searchsorted(times, onsets + RATE_WINDOW)
    for a, b in zip(first, last, strict=True):
        inside[a:b] = True
    counts = np.bincount(
        session.spike_clusters[order][inside], minlength=session.cluster_region.size
    )
    rate = counts / (onsets.size * RATE_WINDOW)
    return (session.cluster_annotation >= GOOD_ANNOTATION) & (rate >= MIN_TRIAL_RATE)


def region_counts(session: Session) -> dict[str, int]:
    regions, counts = np.unique(
        session.cluster_region[neurons(session)], return_counts=True
    )
    return dict(zip(regions.tolist(), counts.tolist(), strict=True))


def enters(
    session: Session,
    *,
    per_side: int = MIN_MISSED_PER_SIDE,
    no_response: bool = True,
) -> bool:
    """Rule 4: enough missed trials, and both regions with enough neurons."""
    kept = missed(session, no_response=no_response)
    left = int(np.sum(kept & (session.contrast_left > 0)))
    right = int(np.sum(kept & (session.contrast_right > 0)))
    counts = region_counts(session)
    return (
        left + right >= MIN_MISSED
        and min(left, right) >= per_side
        and counts.get(TEGMENTUM, 0) >= MIN_UNITS
        and counts.get(CONTROL, 0) >= MIN_UNITS
    )
