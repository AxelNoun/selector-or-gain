"""Evoked EEG response to cortical stimulation, for test 6 (Claar et al. 2023).

The measure follows the article (eLife 12:RP84630, "ERP duration and
magnitude"): the global field power is the standard deviation across EEG
electrodes at each sample of the trial-averaged response, expressed in
standard deviations of its own values before the pulse. The windows and the
statistic are those of decision 37 of `docs/decisions.md`.
"""

from __future__ import annotations

import numpy as np

#: Seconds kept before and after each pulse.
SPAN = 2.0
#: The article replaces the 2 ms after the pulse by the 2 ms before it.
ARTIFACT = 0.002
WINDOWS = {"early": (0.002, 0.05), "rebound": (0.15, 0.3), "late": (0.2, 0.5)}
#: Standard deviations above baseline at which the article counts a response.
THRESHOLD = 3.0


def times(samples: int, rate: float) -> np.ndarray:
    """Time of each sample of a segment centred on the pulse."""
    return (np.arange(samples) - samples // 2) / rate


def prepare(mean_segment: np.ndarray, rate: float) -> np.ndarray:
    """Trial-averaged response, samples by electrodes, ready to be measured.

    Each electrode is referred to its mean before the pulse, and the samples
    of the artifact are replaced by those just before it. Both steps are
    linear, so applying them to the mean over trials equals applying them to
    each trial.
    """
    centre = mean_segment.shape[0] // 2
    response = mean_segment - mean_segment[:centre].mean(axis=0)
    width = int(round(ARTIFACT * rate))
    response[centre : centre + width] = response[centre - width : centre]
    return response


def field_power(response: np.ndarray) -> np.ndarray:
    """Global field power in standard deviations of its baseline values."""
    power = response.std(axis=1)
    baseline = power[: response.shape[0] // 2]
    return (power - baseline.mean()) / baseline.std()


def window_mean(trace: np.ndarray, rate: float, window: tuple[float, float]) -> float:
    t = times(trace.shape[0], rate)
    return float(trace[(t >= window[0]) & (t < window[1])].mean())


def responding(response: np.ndarray, rate: float, window: tuple[float, float]) -> int:
    """Electrodes whose root mean square in the window exceeds three times
    their root mean square before the pulse."""
    t = times(response.shape[0], rate)
    inside = (t >= window[0]) & (t < window[1])
    after = np.sqrt((response[inside] ** 2).mean(axis=0))
    before = np.sqrt((response[t < 0] ** 2).mean(axis=0))
    return int((after > THRESHOLD * before).sum())
