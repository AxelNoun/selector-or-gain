"""Figure 4: test 3, lesion of the switch and anaesthetic dose.

Consumes: the group values of scripts/test3_minert_devor.py (Minert and Devor
          2016, Figure 4C, read by digitisation) and
          results/preparation/lesion_b.txt, the standard output of
          python scripts/preparation/lesion_b.py.
Produces: results/figure_test_3.pdf and .png. One panel of data, one of
          simulation.
Assumption: for model A the dose is the upper threshold of the bistable window
            of the switch, relative to the intact switch; for model B it is the
            GABA_A factor that abolishes ignition, relative to the intact
            brainstem. The two are shown on one logarithmic axis.

Usage: python scripts/figure_test_3.py
"""

import numpy as np
from _figures import (
    INK,
    MODEL_A,
    MODEL_B,
    MUTED,
    SMALL,
    block,
    numbers,
    plt,
    save,
    style,
)
from test3_minert_devor import BILATERAL, CONTROL, PARTIAL

from selector_or_gain.brainstem.switch import MesopontineSwitch

LESIONS = np.linspace(0.0, 0.9, 91)
GROUPS = (
    ("control", CONTROL),
    ("partial\nlesion", PARTIAL),
    ("bilateral\nlesion", BILATERAL),
)


def main() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.8), layout="constrained")

    ax = axes[0]
    style(ax)
    for x, (_, (mean, error, count)) in enumerate(GROUPS):
        ax.plot([x, x], [mean - error, mean + error], color=INK, linewidth=2)
        ax.plot(x, mean, "o", color=INK, markersize=8, markeredgecolor="white")
        ax.annotate(
            f"{count} rats",
            (x, mean + error),
            xytext=(0, 6),
            textcoords="offset points",
            ha="center",
            fontsize=SMALL,
            color=MUTED,
        )
    ax.set(
        xlim=(-0.6, 2.6),
        ylim=(0, 36),
        xticks=range(3),
        ylabel="Pentobarbital at loss of righting (mg/kg)",
        title="Data: mean and standard error\nread from Minert and Devor 2016, Fig. 4C",
    )
    ax.set_xticklabels([name for name, _ in GROUPS])

    ax = axes[1]
    style(ax)
    switch = MesopontineSwitch()
    intact = switch.bistability_window()[1]
    relative = [
        100 * switch.lesioned(f).bistability_window()[1] / intact for f in LESIONS
    ]
    ax.plot(100 * LESIONS, relative, color=MODEL_A, linewidth=2, label="Model A")
    rows = [numbers(line) for line in block("preparation/lesion_b.txt", " lesion")]
    ax.plot(
        [100 * r[0] for r in rows],
        [r[-1] for r in rows],
        "o-",
        color=MODEL_B,
        linewidth=2,
        markersize=6,
        markeredgecolor="white",
        label="Model B",
    )
    ax.axhline(100, color=MUTED, linewidth=0.8)
    ax.set_yscale("log")
    ax.set_yticks(
        (75, 100, 150, 200, 300, 400), ("75", "100", "150", "200", "300", "400")
    )
    ax.minorticks_off()
    ax.set(
        xlabel="Extent of the lesion (%)",
        ylabel="Dose needed, % of intact (log scale)",
        title="Simulation: prediction of each model",
    )
    ax.legend(frameon=False, fontsize=SMALL, loc="upper left")
    print(f"model A at 80% lesion: {relative[80]:.0f}% of the intact dose")
    save(fig, "figure_test_3")


if __name__ == "__main__":
    main()
