"""Brainstem of model A: a current that carries the identity of one stream.

Model B sends one scalar to every selective population alike; model A sends the
same total to one of them. The difference is the distribution, not the amount
and not the areas: the target areas are taken from `vigilance_current`, so the
two models are compared on the one thing that distinguishes them.

The switch gates the current. When the mesopontine switch sits on its sleep
branch no marking is emitted at all, which is how model A states that there is
no selected content under anaesthesia.
"""

from __future__ import annotations

import numpy as np

from selector_or_gain.brainstem.vigilance import ASSOCIATIVE_FRACTION, vigilance_current

__all__ = ["gated_by_switch", "selection_current"]


def selection_current(
    hierarchy: np.ndarray,
    amplitude: float,
    selected: int,
    *,
    populations: int = 2,
    fraction: float = ASSOCIATIVE_FRACTION,
) -> np.ndarray:
    """Additive current (pA) of shape (populations, areas), on one population.

    `selected` names the marked population. The current on every other one is
    zero, and the areas that receive it are exactly those that `vigilance_current`
    targets, so that a comparison with model B isolates the distribution.

    The amplitude is per population, not a budget to be shared: equalising the
    total instead would give the marked population twice what it receives under
    model B, and the difference would then be a difference of dose.
    """
    if populations < 1:
        raise ValueError("populations must be at least one")
    if not 0 <= selected < populations:
        raise ValueError("selected must name one of the populations")
    mask = vigilance_current(hierarchy, 1.0, fraction=fraction)
    current = np.zeros((populations, mask.size))
    current[selected] = amplitude * mask
    return current


def gated_by_switch(current: np.ndarray, awake: np.ndarray | bool) -> np.ndarray:
    """Pass the current only on trials where the switch is on its wake branch.

    `current` has shape (populations, areas) and `awake` one entry per trial, so
    the result has shape (populations, trials, areas), which is what the cortex
    takes as its external input.
    """
    current = np.asarray(current, dtype=float)
    if current.ndim != 2:
        raise ValueError("current must have shape (populations, areas)")
    awake = np.atleast_1d(np.asarray(awake)).astype(bool)
    if awake.ndim != 1:
        raise ValueError("awake must hold one entry per trial")
    return current[:, None, :] * awake[None, :, None]
