"""Reported pain against brainstem and cortical activity, on CoSpine (ds005883).

Each participant receives heat at one temperature about fifteen times and rates
the pain of each stimulus. The activity of a region at each stimulus is read
from the preprocessed functional image, and the ratings of participants held
out are predicted from it. What is computed, and why, is decision 40 of
docs/decisions.md.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.stats import gamma

__all__ = [
    "MIN_VOXELS",
    "Trials",
    "design",
    "held_out_shares",
    "read_trials",
    "region_in_image",
    "register",
    "trial_activity",
]

#: Voxels a region must hold inside the functional image to count.
MIN_VOXELS = 5
#: Cut-off of the cosine drift, in seconds.
DRIFT_PERIOD = 128.0
#: Step of the grid on which the response is convolved, in seconds.
_STEP = 0.1
#: Share of a voxel a region must cover for the voxel to belong to it.
_COVER = 0.5
#: Points sampled along each axis of a voxel to measure that share.
_SUBSAMPLES = (2, 2, 4)
_PAIN = "pain"
_RATING = "rating"
_INTENSITY = "PR"


@dataclass(frozen=True)
class Trials:
    """Heat stimuli of one participant, in seconds from the first volume."""

    onsets: np.ndarray
    durations: np.ndarray
    ratings: np.ndarray
    rating_onsets: np.ndarray
    rating_durations: np.ndarray


def read_trials(events: Path) -> Trials:
    """Stimuli, intensity ratings and rating periods of a table of events."""
    with open(events, newline="", encoding="utf-8") as lines:
        rows = list(csv.DictReader(lines, delimiter="\t"))
    pain = [row for row in rows if row["trial_type"] == _PAIN]
    rating = [row for row in rows if row["trial_type"] == _RATING]

    def column(rows: list[dict], name: str) -> np.ndarray:
        return np.array([float(row[name]) for row in rows])

    return Trials(
        column(pain, "onset"),
        column(pain, "duration"),
        column(pain, _INTENSITY),
        column(rating, "onset"),
        column(rating, "duration"),
    )


def _response(t: np.ndarray) -> np.ndarray:
    """Two-gamma haemodynamic response of SPM, peak near 5 s, undershoot at 15 s."""
    return gamma.pdf(t, 6) - gamma.pdf(t, 16) / 6


def _regressor(
    onsets: np.ndarray, durations: np.ndarray, volumes: int, tr: float
) -> np.ndarray:
    """Boxcars convolved with the response, read at the middle of each volume."""
    fine = np.arange(0, volumes * tr, _STEP)
    box = np.zeros(fine.size)
    for onset, duration in zip(onsets, durations, strict=True):
        box[(fine >= onset) & (fine < onset + duration)] = 1.0
    kernel = _response(np.arange(0, 32, _STEP))
    signal = np.convolve(box, kernel)[: fine.size] * _STEP
    return np.interp((np.arange(volumes) + 0.5) * tr, fine, signal)


def design(trials: Trials, volumes: int, tr: float) -> np.ndarray:
    """Design matrix: one column per stimulus, then rating, drift and constant."""
    columns = [
        _regressor(trials.onsets[[k]], trials.durations[[k]], volumes, tr)
        for k in range(trials.onsets.size)
    ]
    columns.append(
        _regressor(trials.rating_onsets, trials.rating_durations, volumes, tr)
    )
    order = int(np.floor(2 * volumes * tr / DRIFT_PERIOD))
    n = np.arange(volumes)
    columns += [np.cos(np.pi * k * (n + 0.5) / volumes) for k in range(1, order + 1)]
    columns.append(np.ones(volumes))
    return np.column_stack(columns)


def trial_activity(series: np.ndarray, matrix: np.ndarray, trials: int) -> np.ndarray:
    """Response to each stimulus, in percent of the mean of the series."""
    percent = 100 * series / series.mean()
    coefficients, *_ = np.linalg.lstsq(matrix, percent, rcond=None)
    return coefficients[:trials]


def _standardise(values: np.ndarray) -> np.ndarray:
    return (values - values.mean(axis=0)) / values.std(axis=0)


def held_out_shares(
    ratings: list[np.ndarray],
    brainstem: list[np.ndarray],
    cortex: list[np.ndarray],
    covariates: list[np.ndarray] | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Variance of the ratings each side explains beyond the other, held out.

    One entry per participant: ratings (trials), brainstem activity (trials, or
    trials by regions), cortical activity (trials by regions) and, optionally,
    covariates added to every set of predictors. All are standardised within the
    participant. Returns, per participant left out, the share explained by the
    brainstem beyond the cortex, and by the cortex beyond the brainstem.
    """

    def stack(parts: list[np.ndarray]) -> list[np.ndarray]:
        return [_standardise(np.asarray(p, float).reshape(len(p), -1)) for p in parts]

    y = [_standardise(np.asarray(r, float)) for r in ratings]
    stem, cort = stack(brainstem), stack(cortex)
    extra = stack(covariates) if covariates is not None else [None] * len(y)
    sets = []
    for parts in ((cort,), (stem,), (cort, stem)):
        sets.append(
            [
                np.hstack([p[s] for p in parts] + ([e] if e is not None else []))
                for s, e in enumerate(extra)
            ]
        )

    def error(x: list[np.ndarray], out: int) -> float:
        train = [s for s in range(len(y)) if s != out]
        weights, *_ = np.linalg.lstsq(
            np.vstack([x[s] for s in train]),
            np.concatenate([y[s] for s in train]),
            rcond=None,
        )
        return float(np.sum((y[out] - x[out] @ weights) ** 2))

    beyond_cortex, beyond_brainstem = [], []
    for out in range(len(y)):
        total = float(np.sum(y[out] ** 2))
        cortical, stem_only, full = (error(x, out) for x in sets)
        beyond_cortex.append((cortical - full) / total)
        beyond_brainstem.append((stem_only - full) / total)
    return np.array(beyond_cortex), np.array(beyond_brainstem)


def register(anatomical, functional_mean, template):
    """Maps that carry the template to the functional image of a participant.

    The arguments are NIfTI images. Returns the diffeomorphic map between the
    anatomical image and the template, the rigid matrix that sends a point of
    the functional image to the anatomical image, both in millimetres, and the
    anatomical image carried onto the template, to check the alignment.

    The two images of a participant come from one session, so the rigid search
    starts from the coordinates of the scanner. The anatomical image also holds
    the neck: it is cut to the box of the functional image, which holds the
    brain alone, before it is aligned to the template.
    """
    from dipy.align import affine_registration, syn_registration

    _, rigid = affine_registration(anatomical, functional_mean, pipeline=["rigid"])
    last = np.array(functional_mean.shape[:3]) - 1
    corners = np.array(np.meshgrid(*[(0, n) for n in last])).reshape(3, -1).T
    to_anatomical = np.linalg.inv(anatomical.affine) @ rigid @ functional_mean.affine
    box = corners @ to_anatomical[:3, :3].T + to_anatomical[:3, 3]
    low = np.maximum(np.floor(box.min(axis=0)).astype(int), 0)
    high = np.minimum(np.ceil(box.max(axis=0)).astype(int) + 1, anatomical.shape[:3])
    head = anatomical.slicer[low[0] : high[0], low[1] : high[1], low[2] : high[2]]
    _, affine = affine_registration(head, template)
    carried, mapping = syn_registration(head, template, prealign=affine)
    return mapping, rigid, carried


def region_in_image(region, mapping, rigid, shape, grid_to_world) -> np.ndarray:
    """Voxels of the functional image that a region of the template covers.

    `region` is a NIfTI image of the template, positive inside the region. A
    voxel belongs to the region when the region covers at least half of it,
    the share being measured on points spread inside the voxel.
    """
    k = np.array(_SUBSAMPLES)
    finer = np.eye(4)
    finer[:3, :3] = np.diag(1 / k)
    finer[:3, 3] = 0.5 / k - 0.5
    covered = mapping.transform_inverse(
        (np.asarray(region.dataobj) > 0).astype(np.float32),
        interpolation="linear",
        image_world2grid=np.linalg.inv(region.affine),
        out_shape=(np.array(shape) * k).astype(np.int32),
        out_grid2world=rigid @ grid_to_world @ finer,
    )
    share = covered.reshape(shape[0], k[0], shape[1], k[1], shape[2], k[2]).mean(
        axis=(1, 3, 5)
    )
    return share >= _COVER
