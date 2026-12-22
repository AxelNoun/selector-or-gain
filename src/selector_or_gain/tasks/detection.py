"""Detection of a brief stimulus of variable intensity (Klatzmann et al. 2025)."""

from dataclasses import dataclass

import numpy as np

from selector_or_gain.cortex import Cortex, Recording, State


@dataclass(frozen=True)
class DetectionTask:
    """Durations in s. Baseline, trial end and dt are not given in the article."""

    stimulus_duration: float = 0.050
    hit_area: str = "9/46d"
    hit_threshold: float = 15.0
    hit_window: float = 0.500
    stimulus_area: str = "V1"
    baseline: float = 0.200
    after_onset: float = 1.000
    dt: float = 0.0005


def simulate(
    cortex: Cortex,
    task: DetectionTask,
    intensity: float,
    n_trials: int,
    seed: int | np.random.SeedSequence,
    vigilance: np.ndarray | float = 0.0,
    record: tuple[str, ...] = ("V1", "9/46d"),
    record_every: int = 2,
    initial: State | None = None,
) -> Recording:
    """Simulate independent trials. Time zero is stimulus onset.

    Trials start from `initial`, by default the noise-free rest state.
    """
    if n_trials < 1:
        raise ValueError("n_trials must be positive")
    n_areas = len(cortex.areas)
    constant = np.zeros((2, 1, n_areas)) + vigilance
    stimulated = constant.copy()
    stimulated[0, 0, cortex.index(task.stimulus_area)] += intensity

    rng = np.random.default_rng(seed)
    if initial is None:
        initial = cortex.rest(constant, dt=task.dt)
    state = initial.repeat(n_trials)
    columns = [cortex.index(area) for area in record]
    onset = round(task.baseline / task.dt)
    offset = onset + round(task.stimulus_duration / task.dt)
    n_steps = onset + round(task.after_onset / task.dt)

    time, rates = [], []
    for i in range(n_steps):
        external = stimulated if onset <= i < offset else constant
        state = cortex.step(state, external, task.dt, rng)
        if (i + 1) % record_every == 0:
            time.append((i + 1 - onset) * task.dt)
            rates.append(state.r_e[..., columns].astype(np.float32))
    return Recording(np.array(time), np.array(rates))


def late_activity(
    recording: Recording, record: tuple[str, ...], task: DetectionTask
) -> np.ndarray:
    """Mean E1 rate of the hit area over the final window, one value per trial."""
    if task.hit_window > task.after_onset:
        raise ValueError("the hit window must fit after stimulus onset")
    late = recording.time > recording.time[-1] - task.hit_window + task.dt / 2
    return recording.r_e[late, 0, :, record.index(task.hit_area)].mean(axis=0)


def is_hit(
    recording: Recording, record: tuple[str, ...], task: DetectionTask
) -> np.ndarray:
    return late_activity(recording, record, task) > task.hit_threshold
