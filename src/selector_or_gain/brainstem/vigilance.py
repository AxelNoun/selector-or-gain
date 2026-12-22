"""Brainstem of model B: one scalar that carries no stream identity."""

import numpy as np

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
