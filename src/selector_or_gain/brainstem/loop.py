"""Model A as a closed loop: read the cortex, select, mark, at every step.

`ascending.stream_strength` reads, `CompetitiveSelector` selects and
`selection.marking_current` marks. This module chains the three for a batch of
trials, so that the marking can be recomputed from the current cortical state at
each integration step and added to the external input of the next one.

One rule is added here, and it adds no parameter. The selector's weights are
normalised, so on their own they would send the full marking even when the
selector's units are silent, half to each stream, and model A would then act on
a cortex at rest. The marking is therefore emitted only on trials where the
strongest stream exceeds the rheobase of equation 22, b / a, the constant the
selector already shares with the cortex. Below it the selector's units are
below threshold and the brainstem sends nothing.
"""

from __future__ import annotations

import numpy as np

from selector_or_gain.brainstem.ascending import stream_strength
from selector_or_gain.brainstem.selector import CompetitiveSelector
from selector_or_gain.brainstem.vigilance import ASSOCIATIVE_FRACTION, vigilance_current

__all__ = ["model_a_current"]


def model_a_current(
    cortical_currents: np.ndarray,
    hierarchy: np.ndarray,
    selector: CompetitiveSelector,
    amplitude: float,
    *,
    fraction: float = ASSOCIATIVE_FRACTION,
    readout: str = "max",
    direct: np.ndarray | None = None,
) -> np.ndarray:
    """Marking (pA) of shape (populations, trials, areas) from cortical currents.

    `cortical_currents` is the excitatory current of `Cortex.currents`, of shape
    (populations, trials, areas). Each trial is read, selected and marked on its
    own.

    `direct` is a current (pA) that reaches the selector without passing through
    the cortex, one entry per population or one per population and trial. It is
    the direct nociceptive input of model A: added to the strength the brainstem
    reads, never to the cortex, so a stream can be selected and marked while the
    sensory cortex carries nothing for it. It is the one place where the two
    models differ by their input graph rather than by their parameters, and
    model B has no counterpart for it.
    """
    cortical_currents = np.asarray(cortical_currents, dtype=float)
    if cortical_currents.ndim != 3:
        raise ValueError("cortical_currents must be (populations, trials, areas)")
    strength = stream_strength(
        cortical_currents, hierarchy, fraction=fraction, readout=readout
    ).T  # (trials, populations)
    if direct is not None:
        direct = np.asarray(direct, dtype=float)
        if direct.shape not in (strength.shape[1:], strength.T.shape):
            raise ValueError("direct must be (populations,) or (populations, trials)")
        strength = strength + direct.T
    engaged = strength.max(axis=-1) > selector.p.b / selector.p.a
    weights = np.zeros_like(strength)
    if engaged.any():
        weights[engaged] = selector.select(strength[engaged])
    mask = vigilance_current(hierarchy, 1.0, fraction=fraction)
    return amplitude * weights.T[:, :, None] * mask[None, None, :]
