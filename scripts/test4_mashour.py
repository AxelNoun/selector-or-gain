"""Test 4 on Mashour et al. (2021): do executive functions return after simple ones?

Consumes: data/raw/mashour_2021 (see data/download_mashour_2021.py)
Produces: on standard output, for accuracy and for speed, the mean deficit of
          the anaesthetised group on each test at each time, the time of
          return of each test, and the difference of the times of return
          between the executive test and each simple test within participants.
          Each difference comes with its Student interval and, beside it, a
          percentile interval from a bootstrap of both groups, which also
          carries the uncertainty of the learning read on the controls.
Assumption: decision 38 of docs/decisions.md. The frozen file states that the
            two models agree here, so no verdict between them is drawn.

Usage: python scripts/test4_mashour.py
"""

from pathlib import Path

import numpy as np
from scipy.stats import binomtest

from selector_or_gain.analysis import mashour
from selector_or_gain.analysis.verdict import ALPHA_INTERVAL, direction_verdict

RAW = Path(__file__).resolve().parents[1] / "data" / "raw" / "mashour_2021"
TABLES = {
    "accuracy": "elife-59525-fig2-data1-v2.zip",
    "speed": "elife-59525-fig3-data1-v2.zip",
}
EXECUTIVE = "AM"
SIMPLE = ("MP", "PVT")
BESIDE = "NBCK"
DRAWS = 10_000
SEED = 20261230


def redrawn(table: mashour.Scores, exposed: int, pair: tuple[int, int]) -> np.ndarray:
    """Mean difference of the times of return with both groups drawn again."""
    rng = np.random.default_rng(SEED)
    groups = [np.flatnonzero(table.group == exposed)]
    groups.append(np.flatnonzero(table.group != exposed))
    means = np.empty(DRAWS)
    for draw in range(DRAWS):
        rows = np.concatenate([rng.choice(g, g.size) for g in groups])
        again = mashour.Scores(
            table.participants[rows], table.group[rows], table.times, table.change[rows]
        )
        back = mashour.return_times(mashour.deficit(again, exposed), table.times)
        means[draw] = (back[:, pair[0]] - back[:, pair[1]]).mean()
    return means


def compare(table: mashour.Scores, exposed: int, first: str, second: str) -> str:
    """Time of return of `first` minus that of `second`, within participants."""
    pair = (mashour.TESTS.index(first), mashour.TESTS.index(second))
    back = mashour.return_times(mashour.deficit(table, exposed), table.times)
    who = table.participants[table.group == exposed]
    gap = back[:, pair[0]] - back[:, pair[1]]
    low, high = direction_verdict(gap, who).intervals["difference"]
    earlier, later = int((gap < 0).sum()), int((gap > 0).sum())
    same = gap.size - earlier - later
    sign = binomtest(earlier, earlier + later).pvalue if earlier + later else np.nan
    tails = [100 * ALPHA_INTERVAL / 2, 100 * (1 - ALPHA_INTERVAL / 2)]
    drawn_low, drawn_high = np.percentile(redrawn(table, exposed, pair), tails)
    return (
        f"{first} minus {second}: mean {gap.mean():+.2f} h [{low:+.2f}, {high:+.2f}], "
        f"bootstrap [{drawn_low:+.2f}, {drawn_high:+.2f}]; "
        f"{first} earlier in {earlier}, same session in {same}, later in {later}; "
        f"sign test p = {sign:.2g}"
    )


def main() -> None:
    tables = {name: mashour.load(RAW / file) for name, file in TABLES.items()}
    exposed = mashour.anaesthetised_group(list(tables.values()))
    print(f"anaesthetised group: code {exposed} of the files")
    print(f"intervals: Student, {100 * (1 - ALPHA_INTERVAL):.2f}%, on participants")
    print(f"bootstrap: percentiles at the same level, {DRAWS} draws, seed {SEED}")
    for name, table in tables.items():
        gap = mashour.deficit(table, exposed)
        back = mashour.return_times(gap, table.times)
        who = table.participants[table.group == exposed]
        print(
            f"\n== {name}: {who.size} anaesthetised, {(table.group != exposed).sum()}"
            " controls =="
        )
        print("mean deficit, in standard deviations, at each time (h)")
        print("test  " + " ".join(f"{t:6.1f}" for t in table.times))
        for column, test in enumerate(mashour.TESTS):
            row = " ".join(f"{v:+6.2f}" for v in gap[:, :, column].mean(axis=0))
            print(f"{test:5s} {row}")
        print("time of return (h): mean, median, participants not back at 3 h")
        for column, test in enumerate(mashour.TESTS):
            mine = back[:, column]
            late = int((mine == mashour.NOT_RETURNED).sum())
            print(f"{test:5s} {mine.mean():.2f}  {np.median(mine):.2f}  {late}")
        print("executive test against the simple tests")
        for simple in SIMPLE:
            print(compare(table, exposed, EXECUTIVE, simple))
        print("reported beside it, without the same status")
        for simple in SIMPLE:
            print(compare(table, exposed, BESIDE, simple))


if __name__ == "__main__":
    main()
