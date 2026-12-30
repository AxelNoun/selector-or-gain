"""Figure 5: tests 4 and 7, recovery after anaesthesia and the propofol transition.

Consumes: results/test4_mashour.txt and results/test7_huang.txt, the standard
          output of python scripts/test4_mashour.py and of
          python scripts/test7_huang.py.
Produces: results/figure_tests_4_7.pdf and .png. Data, no simulation.
Assumption: none beyond those of the two scripts. Intervals are those they
            print, Student at 98.75% on participants.

Usage: python scripts/figure_tests_4_7.py
"""

from _figures import INK, MUTED, SMALL, block, entry, plt, save, style

TESTS = ("MP", "VOLT", "NBCK", "AM", "PVT", "DSST")
EXECUTIVE = ("AM", "NBCK")
RETURN = "time of return (h): mean, median, participants not back at 3 h"
DIFFERENCES = ("AM minus MP", "AM minus PVT", "NBCK minus MP", "NBCK minus PVT")


def main() -> None:
    fig, axes = plt.subplots(
        1, 3, figsize=(10.5, 3.8), layout="constrained", width_ratios=(1, 1.2, 1)
    )
    accuracy = block("test4_mashour.txt", "== accuracy")
    start = accuracy.index(RETURN) + 1
    times = accuracy[start : start + len(TESTS)]

    ax = axes[0]
    style(ax, "x")
    for y, test in enumerate(TESTS):
        mean = entry(times, test + " ")[0]
        executive = test in EXECUTIVE
        ax.plot(
            mean,
            y,
            "o",
            color=INK,
            markersize=8,
            markerfacecolor="white" if executive else INK,
            markeredgecolor=INK if executive else "white",
        )
    ax.set(
        xlim=(0, 3),
        ylim=(len(TESTS) - 0.5, -0.5),
        yticks=range(len(TESTS)),
        xlabel="Mean time of return of accuracy (h)",
        title="Test 4: return after anaesthesia\nopen dots: executive tests",
    )
    ax.set_yticklabels(TESTS)

    ax = axes[1]
    style(ax, "x")
    ax.axvline(0, color=MUTED, linewidth=0.8)
    for y, name in enumerate(DIFFERENCES):
        mean, low, high = entry(accuracy, name + ":")[:3]
        ax.plot([low, high], [y, y], color=INK, linewidth=2)
        ax.plot(mean, y, "o", color=INK, markersize=8, markeredgecolor="white")
    ax.set(
        ylim=(len(DIFFERENCES) - 0.5, -0.5),
        yticks=range(len(DIFFERENCES)),
        xlabel="Difference of the times of return (h)",
        title="Test 4: executive minus simple test\n"
        "negative: the executive test is back first",
    )
    ax.set_yticklabels(DIFFERENCES)

    ax = axes[2]
    style(ax)
    rows = [line.split() for line in block("test7_huang.txt", "== effect site")]
    returned = 0
    for row in rows:
        if not row[0].startswith("sub-"):
            continue
        back = row[2] != "none"
        returned += back
        ax.plot(
            [0, 1],
            [float(row[3]), float(row[4])],
            "o-" if back else "o:",
            color=INK if back else MUTED,
            linewidth=1,
            markersize=4,
            alpha=0.8,
        )
    ax.set(
        xlim=(-0.4, 1.4),
        ylim=(0, None),
        xticks=(0, 1),
        ylabel="Effect-site propofol of the model (µg/ml)",
        title=f"Test 7: {returned} participants who returned\n"
        "dotted: not returned, last volume",
    )
    ax.set_xticklabels(("loss of\nresponse", "return of\nresponse"))
    for a in axes:
        a.title.set_size(9)
    a.tick_params(labelsize=SMALL)
    save(fig, "figure_tests_4_7")


if __name__ == "__main__":
    main()
