"""Brainstem of model B: one scalar that carries no stream identity."""

from dataclasses import replace

import numpy as np

from selector_or_gain.cortex.parameters import Parameters

ASSOCIATIVE_FRACTION = 0.75


def vigilance_current(
    hierarchy: np.ndarray,
    amplitude: float,
    fraction: float = ASSOCIATIVE_FRACTION,
) -> np.ndarray:
    """Additive current (pA) per area, identical for E1 and E2.

    Klatzmann et al. (2025) apply it to the top 75% of areas ranked by hierarchy.
    """
    hierarchy = np.asarray(hierarchy, dtype=float)
    if not np.all(np.isfinite(hierarchy)):
        raise ValueError("hierarchy must be finite")
    if not 0 <= fraction <= 1:
        raise ValueError("fraction must lie in [0, 1]")
    n_target = round(fraction * hierarchy.size)
    order = np.argsort(hierarchy, kind="stable")
    current = np.zeros(hierarchy.size)
    current[order[hierarchy.size - n_target :]] = amplitude
    return current


def vigilance_gaba(parameters: Parameters, factor: float) -> Parameters:
    """Cortical parameters with every GABA_A conductance scaled by `factor`.

    The second way model B acts on the cortex, next to its additive current: a
    global, stream-blind change of inhibitory gain, which is how B describes
    GABAergic anaesthesia. It scales the inhibition received by the excitatory
    and by the inhibitory populations alike, and carries no stream identity, so
    it stays inside the definition of B. A factor of one returns the shared
    cortex unchanged; it is the third free parameter of model B in
    `predictions/parameter-budget.md`.
    """
    if not np.isfinite(factor) or factor < 0.0:
        raise ValueError("factor must be finite and non-negative")
    return replace(
        parameters,
        g_ei_gaba=factor * parameters.g_ei_gaba,
        g_ii_gaba=factor * parameters.g_ii_gaba,
    )
