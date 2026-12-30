"""Figure 7: test 6, response of the EEG to a cortical pulse, awake and anaesthetised.

Consumes: results/test6_claar.txt, the standard output of
          python scripts/test6_claar.py.
Produces: results/figure_test_6.pdf and .png. Data, no simulation.
Assumption: none beyond those of the script: deep stimulation, highest current
            of each session, every awake trial. Intervals are those it prints,
            Student at 98.75% on animals.

Usage: python scripts/figure_test_6.py
"""

import re

from _figures import INK, MUTED, SMALL, block, numbers, plt, save, style

SECTION = "== deep stimulation, highest current, awake as all trials"
WINDOWS = ("early", "rebound", "late")
THRESHOLD = 3.0  # standard deviations of the baseline, threshold of the article


def main() -> None:
    lines = block("test6_claar.txt", SECTION)
    fig, ax = plt.subplots(figsize=(5.4, 3.8), layout="constrained")
    style(ax)
    ax.axhline(THRESHOLD, color=MUTED, linewidth=0.8, linestyle="--")
    ax.annotate(
        "threshold of a response",
        (0, THRESHOLD),
        xycoords=("axes fraction", "data"),
        xytext=(4, 3),
        textcoords="offset points",
        fontsize=SMALL,
        color=MUTED,
    )
    for x, window in enumerate(WINDOWS):
        (line,) = [s for s in lines if s.startswith(window + ":")]
        above = dict(re.findall(r"(awake|isoflurane) (\d+)", line.split(";")[0]))
        states = (("awake", -0.15, 1), ("isoflurane", 0.15, 2))
        for state, offset, part in states:
            low, high = numbers(line.split(";")[part])[:2]
            filled = state == "awake"
            ax.plot([x + offset] * 2, [low, high], color=INK, linewidth=2)
            ax.plot(
                x + offset,
                (low + high) / 2,
                "o",
                color=INK,
                markersize=8,
                markerfacecolor=INK if filled else "white",
                markeredgecolor="white" if filled else INK,
                label=state if x == 0 else None,
            )
            ax.annotate(
                above[state],
                (x + offset, high),
                xytext=(0, 4),
                textcoords="offset points",
                ha="center",
                fontsize=SMALL,
                color=MUTED,
            )
    ax.set(
        xlim=(-0.6, 2.6),
        ylim=(0, None),
        xticks=range(3),
        ylabel="Response (s.d. of the baseline)",
        title="Test 6: 98.75% interval over 17 animals\n"
        "above each bar: sessions over the threshold, of 18",
    )
    ax.title.set_size(9)
    ax.set_xticklabels(WINDOWS)
    ax.legend(frameon=False, fontsize=SMALL, loc="upper right")
    save(fig, "figure_test_6")


if __name__ == "__main__":
    main()
