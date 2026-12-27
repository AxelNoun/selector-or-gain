"""The ascending limb of model A: what the brainstem reads from the cortex.

The selector needs a strength per stream. Two things make that cheap here, and
both are consequences of rule 1 rather than choices made to fit:

- The cortex already computes a current per selective population, equation 16,
  in pA. The selector's transfer function is equation 22, which takes a current
  in pA. So the brainstem reads the cortical current directly and **no
  conversion parameter is needed**. Reading rates instead would have cost a gain
  and an offset, both free.
- The threshold of equation 22, b / a = 400 pA, sits above the cortical current
  at rest, measured at 238 pA, and below it under a stimulus that engages the
  cortex, measured at 460 pA averaged over the low-hierarchy areas at 250 pA of
  input and 858 pA in V1 itself. The selector is therefore silent when nothing is
  presented, which is what model A has to say, and that falls out of the shared
  parameters rather than from tuning.

Where it reads. Over the areas *below* the hierarchy threshold that
`vigilance_current` uses as its target mask, so the brainstem reads low in the
hierarchy and marks high in it. That reuses the one threshold already in the
models and adds no parameter.

How it reads, and this one was decided after seeing a measurement, which is why
it is stated plainly here. The first version averaged the current over those
areas. Measured that way the selector has no work left to do: at a stimulus of
140 pA and above, the cortex has already resolved the competition on its own,
through the inhibitory population its two selective populations share, and a 1 pA
difference at the input comes out as a 357 pA difference in the cortical current;
below 140 pA the averaged current stays under the 400 pA threshold of equation 22,
so the selector is mute. Both change at the same stimulus, because it is the same
cortical transition, so averaging leaves no regime in which the brainstem could
select anything the cortex has not already selected.

Reading the strongest area instead opens that regime: at 130 and 135 pA the
cortex has not yet resolved anything, a 1 pA input difference giving 18 and 12 pA
of difference, while the selector is active, the strongest sensory area carrying
460 to 491 pA. That window sits at the perceptual threshold, which is where the
question the project asks actually arises. The default is therefore the maximum,
and `readout="mean"` keeps the averaged version available, because the
comparison between the two is itself a result worth being able to reproduce.

The justification for a maximum does not rest on that measurement, and predates
it: in the circuit this selector is taken from, each tectal neuron answers for
its own receptive field rather than for a mean over the cortex, so the strength
of a stream is that of its strongest representation. Averaging dilutes a
localised stimulus among areas that carry none, which is exactly what was seen,
V1 at 858 pA coming out as 445 pA once averaged over ten areas.

This module only reads. Closing the loop, so that the marking is recomputed
from the cortical state at every step, is done in `loop.py`.
"""

from __future__ import annotations

import numpy as np

from selector_or_gain.brainstem.vigilance import ASSOCIATIVE_FRACTION

__all__ = ["sensory_mask", "stream_strength"]


def sensory_mask(
    hierarchy: np.ndarray, *, fraction: float = ASSOCIATIVE_FRACTION
) -> np.ndarray:
    """Areas the brainstem reads from: the complement of the marking's targets.

    `fraction` is the same one `vigilance_current` takes, so the two masks
    partition the cortex exactly.
    """
    hierarchy = np.asarray(hierarchy, dtype=float)
    if hierarchy.ndim != 1:
        raise ValueError("hierarchy must be one-dimensional")
    if hierarchy.size == 0:
        raise ValueError("hierarchy is empty; there is nothing to read")
    if not 0.0 <= fraction <= 1.0:
        raise ValueError("fraction must lie between zero and one")
    threshold = np.quantile(hierarchy, 1.0 - fraction)
    return hierarchy <= threshold


def stream_strength(
    currents: np.ndarray,
    hierarchy: np.ndarray,
    *,
    fraction: float = ASSOCIATIVE_FRACTION,
    readout: str = "max",
) -> np.ndarray:
    """Strength of each stream, in pA, as the brainstem sees it.

    `currents` is the excitatory current of the cortex, equation 16, with the
    area axis last and the population axis first. The returned array drops the
    area axis, so (populations, areas) gives (populations,) and
    (populations, trials, areas) gives (populations, trials). That is the shape
    `CompetitiveSelector.select` expects once the population axis is moved last.

    `readout` is "max", the strongest sensory area, or "mean", their average.
    The module docstring says what each one does to the model, and why the first
    is the default.
    """
    currents = np.asarray(currents, dtype=float)
    if currents.ndim < 2:
        raise ValueError("currents must carry at least a population and an area axis")
    if readout not in ("max", "mean"):
        raise ValueError("readout must be either max or mean")
    mask = sensory_mask(hierarchy, fraction=fraction)
    if mask.size != currents.shape[-1]:
        raise ValueError("hierarchy and currents disagree on the number of areas")
    # `mask` always keeps at least the lowest area, the quantile being inclusive,
    # so there is no empty-mask case left to guard here.
    sensory = currents[..., mask]
    return sensory.max(axis=-1) if readout == "max" else sensory.mean(axis=-1)
