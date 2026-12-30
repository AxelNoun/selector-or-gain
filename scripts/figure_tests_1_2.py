"""Figure 3: tests 1 and 2, what the recorded tegmentum carries.

Consumes: results/test1_steinmetz.txt, results/test2_steinmetz.txt and
          results/test1_ibl.txt, the standard output of the scripts of the same
          name (python scripts/test1_steinmetz.py 8 > results/test1_steinmetz.txt
          and so on), and results/test1_ibl_scores.tsv, which test1_ibl.py
          writes itself.
Produces: results/figure_tests_1_2.pdf and .png. Data, no simulation.
Assumption: none beyond those of the three scripts. Intervals are those they
            print, at 98.75% on animal means.

Usage: python scripts/figure_tests_1_2.py
"""

import csv
import re
from collections import defaultdict

import numpy as np
from _figures import INK, MUTED, RESULTS, SMALL, block, entry, plt, save, style

DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
RECORD = "== missed trial: stillness and no response =="
SCORE = "Balanced accuracy minus its null"
NAMES = {
    "MRN": "midbrain\nreticular nucleus",
    "VISp": "primary\nvisual cortex",
    "MOs": "secondary\nmotor cortex",
}


def sessions(name: str, columns: tuple[int, int]) -> np.ndarray:
    """Scores of the two regions, one row per session kept by the rule of record."""
    rows = [line.replace("|", " ").split() for line in block(name, RECORD)]
    kept = [r for r in rows if len(r) > max(columns) and DATE.fullmatch(r[1])]
    return np.array([[float(r[c]) for c in columns] for r in kept])


def pairs(ax, scores: np.ndarray, regions: tuple[str, str], title: str) -> None:
    style(ax)
    ax.axhline(0, color=MUTED, linewidth=0.8)
    for row in scores:
        ax.plot([0, 1], row, color=MUTED, linewidth=1)
        ax.plot([0, 1], row, "o", color=INK, markersize=7, markeredgecolor="white")
    ax.set(xlim=(-0.5, 1.5), xticks=(0, 1), title=title)
    ax.set_xticklabels([NAMES[r] for r in regions])


def main() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.8), layout="constrained", sharey=True)
    first = sessions("test1_steinmetz.txt", (4, 7))
    pairs(
        axes[0],
        first,
        ("MRN", "VISp"),
        f"Test 1, missed trials: side\n{len(first)} sessions, inconclusive",
    )
    axes[0].set_ylabel(SCORE)

    animals = defaultdict(lambda: defaultdict(list))
    with open(RESULTS / "test1_ibl_scores.tsv", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file, delimiter="\t"):
            animals[row["region"]][row["animal"]].append(float(row["score"]))
    printed = block("test1_ibl.txt", "== intervals at 98.75% on animal means")
    ax = axes[1]
    style(ax)
    ax.axhline(0, color=MUTED, linewidth=0.8)
    rng = np.random.default_rng(0)  # horizontal spread of the dots only
    for x, region in enumerate(("MRN", "VISp")):
        means = np.array([np.mean(v) for v in animals[region].values()])
        _, count, low, high = entry(printed, f"{region}:")[:4]
        if count != len(means):
            raise SystemExit(
                f"{region}: {len(means)} animals read, {count:.0f} printed"
            )
        ax.plot(
            x + rng.uniform(-0.18, 0.18, len(means)),
            means,
            "o",
            color=MUTED,
            markersize=4,
            alpha=0.6,
            markeredgewidth=0,
        )
        ax.plot([x + 0.32] * 2, [low, high], color=INK, linewidth=2)
        ax.plot(x + 0.32, means.mean(), "o", color=INK, markersize=7, mec="white")
        ax.annotate(
            f"{len(means)} animals",
            (x, 0.97),
            xycoords=("data", "axes fraction"),
            ha="center",
            va="top",
            fontsize=SMALL,
            color=MUTED,
        )
    ax.set(
        xlim=(-0.5, 1.6),
        xticks=(0, 1),
        title="Test 1, IBL, detected trials: side\nreplication, no verdict",
    )
    ax.set_xticklabels([NAMES["MRN"], NAMES["VISp"]])

    second = sessions("test2_steinmetz.txt", (4, 9))
    pairs(
        axes[2],
        second,
        ("MRN", "MOs"),
        f"Test 2: detected against missed\n{len(second)} sessions, inconclusive",
    )
    save(fig, "figure_tests_1_2")


if __name__ == "__main__":
    main()
