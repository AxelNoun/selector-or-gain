"""IBL Brain-Wide Map: inclusion rules, trial selection and null of test 1.

The rules are those frozen in `predictions/test-1-brainstem-specificity.md`
for the replication on detected trials. What the frozen file leaves open is
set here and listed in decision 36 of `docs/decisions.md`.

The tables are the aggregates of the public release (one row per unit, one row
per trial) and the session table of its cache; see `data/download_ibl.py`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

#: Tested region, then the nuclei reported one by one without a verdict.
TEGMENTUM = "MRN"
REPORTED = ("PPN", "LDT", "CUN", "PRNr", "PRNc")
CONTROL = "VISp"
#: Counted for coverage only: the parabrachial nucleus is named by step 3 of the
#: plan and by no frozen file.
COVERAGE_ONLY = ("PB",)

MIN_TRIALS = 400
FIRST_MOVEMENT = (0.08, 2.0)
MIN_UNITS = 5
MIN_UNITS_ALL = 20
GOOD_LABEL = 1.0

WINDOW = (0.0, 0.125)
EARLIEST_MOVEMENT = 0.125
#: Same floors as the replication on Steinmetz et al. (decision 35).
MIN_DETECTED = 12
MIN_DETECTED_PER_SIDE = 5
#: Arousal covariate: the window of the secondary analysis on Steinmetz et al.
PUPIL_WINDOW = (-0.2, 0.0)

#: Generative process of the task (IBL et al. 2021, eLife 10:e63711, Methods):
#: 90 trials at 0.5, then blocks at 0.2 or 0.8 whose lengths follow an
#: exponential of scale 60 truncated to the open range 20 to 100.
UNBIASED_TRIALS = 90
BLOCK_SCALE = 60.0
BLOCK_RANGE = (20.0, 100.0)
BLOCK_PROBABILITIES = (0.2, 0.8)

_VISP_LAYER = re.compile(r"VISp(1|2/3|4|5|6a|6b)")


def region_of(acronym: str) -> str:
    """Allen acronym of a unit, with the layers of VISp merged.

    The tegmental nuclei have no subdivision in the atlas, so their acronym is
    kept as it is. VISpm, VISpl and VISpor are other areas and stay apart.
    """
    return CONTROL if _VISP_LAYER.fullmatch(acronym) else acronym


@dataclass(frozen=True)
class Tables:
    """Units and trials of the release, as numpy arrays."""

    unit_eid: np.ndarray
    unit_pid: np.ndarray
    unit_uuid: np.ndarray
    unit_spikes: np.ndarray
    unit_label: np.ndarray
    unit_region: np.ndarray
    trial_eid: np.ndarray
    trials: dict[str, np.ndarray]
    subject: dict[str, str]
    session_path: dict[str, str]

    def session_trials(self, eid: str) -> dict[str, np.ndarray]:
        mine = self.trial_eid == eid
        return {name: column[mine] for name, column in self.trials.items()}


def load_tables(root: Path) -> Tables:
    units = pq.read_table(
        root / "aggregates" / "clusters.pqt",
        columns=["eid", "pid", "uuids", "spike_count", "label", "acronym"],
    ).to_pydict()
    trials = pq.read_table(root / "aggregates" / "trials.pqt").to_pydict()
    sessions = pq.read_table(root / "cache" / "sessions.pqt").to_pylist()
    return Tables(
        unit_eid=np.array(units["eid"]),
        unit_pid=np.array(units["pid"]),
        unit_uuid=np.array(units["uuids"]),
        unit_spikes=np.array(units["spike_count"], dtype=np.int64),
        unit_label=np.array(units["label"], dtype=float),
        unit_region=np.array([region_of(a) for a in units["acronym"]]),
        trial_eid=np.array(trials.pop("eid")),
        trials={k: np.array(v, dtype=float) for k, v in trials.items()},
        subject={s["id"]: s["subject"] for s in sessions},
        session_path={
            s["id"]: f"{s['lab']}/Subjects/{s['subject']}/{s['date']}/{s['number']:03d}"
            for s in sessions
        },
    )


def first_movement(trials: dict[str, np.ndarray]) -> np.ndarray:
    return trials["firstMovement_times"] - trials["stimOn_times"]


def analysed(trials: dict[str, np.ndarray]) -> np.ndarray:
    """Trials the IBL article analyses: first movement between 0.08 and 2 s."""
    delay = first_movement(trials)
    return (delay >= FIRST_MOVEMENT[0]) & (delay <= FIRST_MOVEMENT[1])


def contrast(trials: dict[str, np.ndarray]) -> np.ndarray:
    left = np.nan_to_num(trials["contrastLeft"], nan=0.0)
    right = np.nan_to_num(trials["contrastRight"], nan=0.0)
    return np.maximum(left, right)


def right_side(trials: dict[str, np.ndarray]) -> np.ndarray:
    """1 where the stimulus is on the right, 0 where it is on the left."""
    return (~np.isnan(trials["contrastRight"])).astype(int)


def detected(trials: dict[str, np.ndarray]) -> np.ndarray:
    """Analysed trials with a visible stimulus, a correct turn, and no movement
    inside the decoding window."""
    return (
        analysed(trials)
        & (first_movement(trials) >= EARLIEST_MOVEMENT)
        & (contrast(trials) > 0)
        & (trials["feedbackType"] == 1)
    )


def enough_detected(trials: dict[str, np.ndarray]) -> bool:
    per_side = np.bincount(right_side(trials)[detected(trials)], minlength=2)
    return per_side.sum() >= MIN_DETECTED and per_side.min() >= MIN_DETECTED_PER_SIDE


def region_sessions(tables: Tables, region: str) -> dict[str, np.ndarray]:
    """Sessions that record the region, with the rows of its good units.

    A session enters with at least `MIN_UNITS` good units of the region. The
    result is empty when the sessions that enter hold fewer than
    `MIN_UNITS_ALL` such units together.
    """
    rows = np.flatnonzero(
        (tables.unit_region == region) & (tables.unit_label == GOOD_LABEL)
    )
    kept = {}
    for eid in np.unique(tables.unit_eid[rows]):
        mine = rows[tables.unit_eid[rows] == eid]
        if mine.size >= MIN_UNITS:
            kept[str(eid)] = mine
    if sum(mine.size for mine in kept.values()) < MIN_UNITS_ALL:
        return {}
    return kept


def pseudo_sides(n_trials: int, rng: np.random.Generator) -> np.ndarray:
    """Stimulus side (1 right, 0 left) of one pseudo-session of the task."""
    probability_left = [0.5] * UNBIASED_TRIALS
    block = BLOCK_PROBABILITIES[rng.integers(2)]
    while len(probability_left) < n_trials:
        length = rng.exponential(BLOCK_SCALE)
        while not BLOCK_RANGE[0] < length < BLOCK_RANGE[1]:
            length = rng.exponential(BLOCK_SCALE)
        probability_left += [block] * int(length)
        block = sum(BLOCK_PROBABILITIES) - block
    probability_left = np.array(probability_left[:n_trials])
    return (rng.random(n_trials) >= probability_left).astype(int)


def null_sides(
    n_trials: int,
    kept: np.ndarray,
    count: int,
    rng: np.random.Generator,
    floor: int,
) -> tuple[np.ndarray, int]:
    """Sides of `count` pseudo-sessions on the kept trials, and the redraws.

    A pseudo-session with fewer than `floor` kept trials on one side cannot be
    cross-validated and is drawn again.
    """
    drawn, redrawn = [], 0
    while len(drawn) < count:
        sides = pseudo_sides(n_trials, rng)[kept]
        if np.bincount(sides, minlength=2).min() < floor:
            redrawn += 1
            continue
        drawn.append(sides)
    return np.array(drawn), redrawn


def window_counts(
    spike_times: np.ndarray,
    spike_clusters: np.ndarray,
    clusters: np.ndarray,
    onsets: np.ndarray,
    window: tuple[float, float] = WINDOW,
) -> np.ndarray:
    """Spikes of each cluster in the window after each onset, trials by units.

    `spike_times` is sorted. A trial without onset time (NaN) gets zeros; such
    a trial has no first-movement delay and never passes `analysed`.
    """
    counts = np.zeros((onsets.size, clusters.size), dtype=np.int32)
    timed = ~np.isnan(onsets)
    for column, cluster in enumerate(clusters):
        times = spike_times[spike_clusters == cluster]
        start = np.searchsorted(times, onsets[timed] + window[0], side="left")
        stop = np.searchsorted(times, onsets[timed] + window[1], side="left")
        counts[timed, column] = stop - start
    return counts


def pupil_before(
    frame_times: np.ndarray,
    diameter: np.ndarray,
    onsets: np.ndarray,
    window: tuple[float, float] = PUPIL_WINDOW,
) -> tuple[np.ndarray, np.ndarray]:
    """Mean pupil diameter in the window before each onset, and its frames.

    `frame_times` is sorted. Frames without a diameter are left out; a trial
    with no valid frame in the window, or without onset time, gets NaN.
    """
    valid = ~np.isnan(diameter)
    times, values = frame_times[valid], diameter[valid]
    total = np.concatenate([[0.0], np.cumsum(values)])
    pupil = np.full(onsets.size, np.nan)
    frames = np.zeros(onsets.size, dtype=np.int32)
    timed = ~np.isnan(onsets)
    start = np.searchsorted(times, onsets[timed] + window[0], side="left")
    stop = np.searchsorted(times, onsets[timed] + window[1], side="left")
    frames[timed] = stop - start
    with np.errstate(invalid="ignore"):
        pupil[timed] = (total[stop] - total[start]) / (stop - start)
    return pupil, frames
