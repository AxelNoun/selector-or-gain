"""Propofol at the loss and at the return of a response, on OpenNeuro ds006623.

The data set (Huang et al., Scientific Data 13:127) gives, for each volunteer,
the volume at which the squeeze on instruction is lost while propofol rises
and the volume at which it returns while propofol washes out, and the modelled
concentration of propofol at every volume. What is computed from them, and
why, is decision 39 of docs/decisions.md.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np

__all__ = [
    "LOSS_RUN",
    "RETURN_RUN",
    "Transition",
    "concentration",
    "stated_loss",
    "transitions",
]

#: Task runs in which the authors time the loss and the return.
LOSS_RUN = 2
RETURN_RUN = 3
_TABLE = "LOR_ROR_Timing.csv"
_MISSING = "N/A"
_INFO = "Participant_Info.csv"
_STATED = "LOR ESC"


@dataclass(frozen=True)
class Transition:
    """Volumes of the loss and of the return of the response, counted from 1.

    `returned` is None when the response had not returned by the end of the
    run, which the table of the authors writes N/A.
    """

    participant: str
    lost: int
    returned: int | None


def transitions(derivatives: Path) -> list[Transition]:
    """Read the table of the authors, one row per participant."""
    with (derivatives / _TABLE).open(newline="", encoding="ascii") as stream:
        rows = [row for row in csv.reader(stream) if any(cell.strip() for cell in row)]
    header, body = rows[0], rows[1:]
    if f"task{LOSS_RUN}" not in header[1] or f"task{RETURN_RUN}" not in header[2]:
        raise ValueError(f"unexpected columns in {_TABLE}: {header}")
    found = []
    for participant, lost, returned in body:
        back = None if returned.strip() == _MISSING else int(returned)
        found.append(Transition(participant.strip(), int(lost), back))
    return found


def stated_loss(derivatives: Path) -> dict[str, float]:
    """Target concentration at the loss of the response, as the authors list it."""
    with (derivatives / _INFO).open(newline="", encoding="ascii") as stream:
        rows = [row for row in csv.reader(stream) if any(cell.strip() for cell in row)]
    column = rows[0].index(_STATED)
    return {row[0].strip(): float(row[column]) for row in rows[1:]}


def concentration(
    derivatives: Path, participant: str, run: int, kind: str, volume: int | None
) -> float:
    """Modelled concentration at a volume of a task run, or at its last volume.

    `kind` is "ESC" for the effect site and "PLAS" for the plasma. `volume` is
    counted from 1, as in the table of the authors; None reads the last one.
    """
    name = f"{participant}_task{run}_{kind}.1D"
    series = np.loadtxt(derivatives / "Propofol_Infusion" / participant / name)
    if volume is None:
        return float(series[-1])
    if not 1 <= volume <= series.size:
        raise ValueError(f"volume {volume} is outside the {series.size} of {name}")
    return float(series[volume - 1])
