"""Figure 6: test 5, heat pain in the brainstem and in the cortex.

Consumes: results/test5_cospine.txt and results/test5_cospine_ants.txt, the
          standard output of python scripts/test5_cospine.py and of
          python scripts/test5_cospine_ants.py.
Produces: results/figure_test_5.pdf and .png. Data, no simulation.
Assumption: none beyond those of the two scripts. Intervals are those they
            print, Student at 98.75% on participants.

Usage: python scripts/figure_test_5.py
"""

from _figures import INK, MUTED, block, entry, plt, save, style

REGIONS = (("selector", "tegmental\nmask"), ("frontal", "frontal\ncortex"))
REGIONS += (("insula", "insula"),)
SHARES = (
    ("selector beyond the cortex", "brainstem\nbeyond cortex"),
    ("cortex beyond selector", "cortex\nbeyond brainstem"),
)


def main() -> None:
    fig, axes = plt.subplots(
        1, 3, figsize=(10.5, 3.8), layout="constrained", width_ratios=(1, 1, 1.3)
    )
    response = block("test5_cospine.txt", "== response to heat")
    panels = (
        ("response in percent", "Response to heat (% of the mean signal)"),
        ("correlation with the rating", "Correlation with the rating, per participant"),
    )
    for ax, (measure, label) in zip(axes, panels, strict=False):
        style(ax)
        ax.axhline(0, color=MUTED, linewidth=0.8)
        for x, (region, _) in enumerate(REGIONS):
            mean, low, high = entry(response, f"{region}, {measure}:")[:3]
            ax.plot([x, x], [low, high], color=INK, linewidth=2)
            ax.plot(x, mean, "o", color=INK, markersize=8, markeredgecolor="white")
        ax.set(xlim=(-0.6, 2.6), xticks=range(3), ylabel=label)
        ax.set_xticklabels([name for _, name in REGIONS])
    axes[0].set_title("39 participants, mean and 98.75% interval", fontsize=9)

    ax = axes[2]
    style(ax)
    ax.axhline(0, color=MUTED, linewidth=0.8)
    shares = block("test5_cospine_ants.txt", "== variance of the rating")
    for x, (name, _) in enumerate(SHARES):
        for offset, tool in ((-0.15, "DIPY"), (0.15, "ANTs")):
            mean, low, high = entry(shares, f"{tool}, {name}:")[:3]
            first = tool == "DIPY"
            ax.plot([x + offset] * 2, [low, high], color=INK, linewidth=2)
            ax.plot(
                x + offset,
                mean,
                "o",
                color=INK,
                markersize=8,
                markerfacecolor=INK if first else "white",
                markeredgecolor="white" if first else INK,
                label=f"alignment with {tool}" if x == 0 else None,
            )
    ax.set(
        xlim=(-0.6, 1.6),
        xticks=range(2),
        ylabel="Share of the variance of the rating,\nparticipant left out",
    )
    ax.set_xticklabels([label for _, label in SHARES])
    ax.set_title("What each side adds to the other", fontsize=9)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    save(fig, "figure_test_5")


if __name__ == "__main__":
    main()
