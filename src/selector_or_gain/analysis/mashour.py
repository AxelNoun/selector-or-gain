"""Return of cognitive tests after anaesthesia, on Mashour et al. (2021).

The source data of Figures 2 and 3 of the article (eLife 10:e59525) hold, for
60 participants in two groups, a standardised score on six tests at baseline
and at seven times after the return of consciousness. What is computed from
them, and why, is decision 38 of docs/decisions.md.
"""

from __future__ import annotations

import csv
import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

__all__ = [
    "NOT_RETURNED",
    "TESTS",
    "Scores",
    "anaesthetised_group",
    "deficit",
    "load",
    "return_times",
]

#: Columns of the source data, in the order of the files.
TESTS = ("MP", "VOLT", "NBCK", "AM", "PVT", "DSST")
#: Time given to a participant who has not returned at the last session, in
#: hours: the time the next session would have had. A lower bound.
NOT_RETURNED = 3.5


@dataclass(frozen=True)
class Scores:
    """One table of the source data.

    `change` is the score minus the baseline of the participant, with axes
    participant, time and test. `group` is the code of the file, 0 or 1.
    """

    participants: np.ndarray
    group: np.ndarray
    times: np.ndarray
    change: np.ndarray


def load(archive: Path) -> Scores:
    """Read the only table of an archive of source data."""
    with zipfile.ZipFile(archive) as bundle:
        (name,) = bundle.namelist()
        text = bundle.read(name).decode("ascii")
    # The files end their lines with a bare carriage return.
    rows = list(csv.DictReader(io.StringIO(text, newline=None)))
    participants = np.array(sorted({row["id"] for row in rows}))
    times = np.array(sorted({float(row["time"]) for row in rows}))
    change = np.full((participants.size, times.size, len(TESTS)), np.nan)
    group = np.full(participants.size, -1)
    for row in rows:
        who = int(np.searchsorted(participants, row["id"]))
        when = int(np.searchsorted(times, float(row["time"])))
        if not np.isnan(change[who, when, 0]):
            raise ValueError(f"{row['id']} has two rows at time {row['time']}")
        if group[who] not in (-1, int(row["trt"])):
            raise ValueError(f"{row['id']} changes group")
        group[who] = int(row["trt"])
        change[who, when] = [
            float(row[test]) - float(row[f"{test}_base"]) for test in TESTS
        ]
    if np.isnan(change).any():
        raise ValueError(f"{archive.name} lacks a participant at some time")
    return Scores(participants, group, times, change)


def anaesthetised_group(tables: list[Scores]) -> int:
    """Code of the group that falls furthest below baseline at the first time.

    The files give no legend for the code. Raises if that group is not below
    its baseline at the first time on every test of every table, which is what
    the article reports and what the reading of the code rests on.
    """
    codes = np.unique(np.concatenate([table.group for table in tables]))
    if codes.size != 2:
        raise ValueError("the tables do not hold two groups")
    first = {
        code: np.concatenate(
            [table.change[table.group == code, 0].mean(axis=0) for table in tables]
        )
        for code in codes
    }
    chosen = min(codes, key=lambda code: first[code].mean())
    if (first[chosen] >= 0).any():
        raise ValueError("the lower group is not below baseline on every test")
    return int(chosen)


def deficit(table: Scores, anaesthetised: int) -> np.ndarray:
    """Change from baseline minus that of the controls at the same time.

    The controls sit the same sessions without anaesthesia, so their mean
    change is the learning that repeated testing brings. Axes: anaesthetised
    participant, time, test.
    """
    exposed = table.group == anaesthetised
    if exposed.all() or not exposed.any():
        raise ValueError("one of the two groups is empty")
    learning = table.change[~exposed].mean(axis=0)
    return table.change[exposed] - learning


def return_times(gap: np.ndarray, times: np.ndarray) -> np.ndarray:
    """First time at which each participant is at or above the controls.

    `gap` is the output of `deficit`. A participant who never is receives
    `NOT_RETURNED`. Axes of the result: participant, test.
    """
    back = gap >= 0
    first = np.argmax(back, axis=1)
    return np.where(back.any(axis=1), times[first], NOT_RETURNED)
