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

from selector_or_gain.brainstem.vigilance import (
    ASSOCIATIVE_FRACTION,
    vigilance_current,
    vigilance_gaba,
)
from selector_or_gain.cortex.parameters import Parameters

__all__ = [
    "cortex_under_switch",
    "gated_by_switch",
    "marking_current",
    "selection_current",
]


def marking_current(
    hierarchy: np.ndarray,
    amplitude: float,
    weights: np.ndarray,
    *,
    fraction: float = ASSOCIATIVE_FRACTION,
) -> np.ndarray:
    """Additive current (pA) of shape (populations, areas), split by `weights`.

    `weights` is what the selector returns: one weight per population, summing
    to one. The current on population k is `amplitude * weights[k]` over the
    target areas, so `amplitude` keeps being the per-population amplitude of
    decision 13 and the comparison with model B is unchanged.

    Graded weights, not a single winner, are what Mysore and Knudsen (2012)
    report for the circuit this selector follows: the losing stream keeps a
    response that scales with its own strength. `selection_current` below is the
    hard winner-take-all limit of this, kept because it is the simplest case to
    reason about and because the sensitivity analysis was run with it.
    """
    weights = np.atleast_1d(np.asarray(weights, dtype=float))
    if weights.ndim != 1:
        raise ValueError("weights must hold one entry per population")
    if weights.size < 1:
        raise ValueError("there must be at least one population")
    if np.any(weights < 0.0):
        raise ValueError("weights cannot be negative")
    mask = vigilance_current(hierarchy, 1.0, fraction=fraction)
    return amplitude * weights[:, None] * mask[None, :]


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
    weights = np.zeros(populations)
    weights[selected] = 1.0
    return marking_current(hierarchy, amplitude, weights, fraction=fraction)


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


def cortex_under_switch(
    parameters: Parameters, awake: bool, factor: float
) -> Parameters:
    """Cortical parameters of variant A-prime: the sleep branch inhibits the cortex.

    Model A as specified lets the switch gate the marking and nothing else. That
    was found, after simulation and before any data, not to silence the cortex
    (decision 28). This variant is declared post hoc and kept apart from the
    model as specified: on the sleep branch of the switch the GABA_A conductances
    of the cortex are scaled by `factor`, on the wake branch the shared cortex is
    returned untouched. The anaesthetic still acts on the switch alone; the
    cortical change is a consequence of the switch, which is the claim of Devor
    and Baron, and it reuses the operation model B already has so that no second
    mechanism is introduced. `factor` is a sixth free parameter, counted in
    `selector_or_gain.budget.VARIANT_A_PRIME`.
    """
    if not isinstance(awake, (bool, np.bool_)):
        raise ValueError("awake must be a single boolean: one cortex, one state")
    return parameters if awake else vigilance_gaba(parameters, factor)
