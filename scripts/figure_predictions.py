"""Figure 2: what the brainstem sends to each stream, under model A and model B.

Consumes: data/derived/connectivity.npz and data/raw/spine_counts.csv
          (data/README.md).
Produces: results/figure_predictions.pdf and .png. Simulation, no data.
Assumption: one stream receives 250 pA in V1 for the whole trial, the other
            nothing. Model A in closed loop, marking of 60 pA; model B with a
            vigilance current of 60 pA. Mean over 50 trials, seed 20261231,
            same cortex, same noise and same axes for both models. The current
            from the brainstem is its largest value over the areas.

Usage: python scripts/figure_predictions.py
"""

import numpy as np
from _figures import INK, MODEL_A, MODEL_B, MUTED, ROOT, SMALL, plt, save, style

from selector_or_gain.brainstem.loop import model_a_current
from selector_or_gain.brainstem.selector import CompetitiveSelector
from selector_or_gain.brainstem.vigilance import vigilance_current
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts

SEED = 20261231
TRIALS = 50
DT = 0.0005
ONSET, END = 0.1, 1.1
STIMULUS = 250.0  # pA
AMPLITUDE = 60.0  # pA, marking of A and vigilance of B
AREAS = ("V1", "9/46d")
STREAMS = ("stimulated stream", "other stream")
COLOUR = {"A": MODEL_A, "B": MODEL_B}


def simulate(model: str):
    """Mean over trials of the brainstem current and of the rates, per stream."""
    c = load_connectivity(ROOT / "data/derived/connectivity.npz")
    cortex = Cortex(
        c.areas,
        c.fln,
        c.sln,
        rescale_spine_count(
            load_spine_counts(ROOT / "data/raw/spine_counts.csv", c.areas)
        ),
    )
    n = len(c.areas)
    index = [cortex.index(area) for area in AREAS]
    selector = CompetitiveSelector()
    gain = np.repeat(vigilance_current(c.hierarchy, AMPLITUDE)[None, None, :], 2, 0)
    background = gain if model == "B" else np.zeros((2, 1, n))
    state = cortex.rest(background, duration=3.0).repeat(TRIALS)
    rng = np.random.default_rng(SEED)
    steps, onset = round(END / DT), round(ONSET / DT)
    current = np.zeros((steps, 2))
    rates = np.zeros((steps, 2, len(AREAS)))
    for k in range(steps):
        ext = np.zeros((2, TRIALS, n))
        if k >= onset:
            ext[0, :, index[0]] += STIMULUS
        if model == "A":
            cortical, _ = cortex.currents(state, ext)
            sent = model_a_current(cortical, c.hierarchy, selector, AMPLITUDE)
        else:
            sent = np.broadcast_to(gain, ext.shape)
        current[k] = sent.max(axis=2).mean(axis=1)
        state = cortex.step(state, ext + sent, DT, rng)
        rates[k] = state.r_e[:, :, index].mean(axis=1)
    time = (np.arange(steps) - onset) * DT * 1e3
    return time, current, rates


def main() -> None:
    found = {model: simulate(model) for model in ("A", "B")}
    rows = ("Current from the brainstem (pA)", *(f"Rate in {a} (Hz)" for a in AREAS))
    fig, axes = plt.subplots(
        3, 2, figsize=(7.2, 6.6), layout="constrained", sharex=True, sharey="row"
    )
    for column, (model, (time, current, rates)) in enumerate(found.items()):
        series = (current, rates[:, :, 0], rates[:, :, 1])
        for row, values in enumerate(series):
            ax = axes[row, column]
            style(ax)
            ax.axvline(0, color=MUTED, linewidth=0.8, linestyle=":")
            for stream in (0, 1):
                ax.plot(
                    time,
                    values[:, stream],
                    color=COLOUR[model],
                    linewidth=2 if stream == 0 else 1.2,
                    linestyle="-" if stream == 0 else "--",
                    label=STREAMS[stream],
                )
            if np.allclose(values[:, 0], values[:, 1]):
                ax.annotate(
                    "the two streams coincide",
                    (0.5, values[-1, 0]),
                    xycoords=("axes fraction", "data"),
                    xytext=(0, -12),
                    textcoords="offset points",
                    ha="center",
                    fontsize=SMALL,
                    color=MUTED,
                )
            if column == 0:
                ax.set_ylabel(rows[row])
        axes[0, column].set_title(
            f"Model {model}: {'selector' if model == 'A' else 'global gain'}",
            color=INK,
        )
        axes[0, column].legend(frameon=False, fontsize=SMALL, loc="center right")
        axes[2, column].set_xlabel("Time from stimulus onset (ms)")
    fig.suptitle(
        f"Simulation: {STIMULUS:.0f} pA in V1 of one stream, mean of {TRIALS} trials",
        fontsize=9,
        color=MUTED,
    )
    for model, (time, current, rates) in found.items():
        late = time >= 700
        print(
            f"model {model}, 700 to 1000 ms: current to the stimulated stream "
            f"{current[late, 0].mean():.1f} pA, to the other "
            f"{current[late, 1].mean():.1f} pA; 9/46d {rates[late, 0, 1].mean():.1f} "
            f"and {rates[late, 1, 1].mean():.1f} Hz"
        )
    save(fig, "figure_predictions")


if __name__ == "__main__":
    main()
