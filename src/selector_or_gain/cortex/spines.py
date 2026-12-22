"""Dendritic spine counts, read from a file that is not redistributed."""

import csv
from os import PathLike

import numpy as np


def load_spine_counts(path: str | PathLike, areas: tuple[str, ...]) -> np.ndarray:
    """Read a CSV with columns area and spine_count, in the order of `areas`."""
    with open(path, newline="", encoding="utf-8") as file:
        rows = [
            (row["area"], float(row["spine_count"])) for row in csv.DictReader(file)
        ]
    counts = dict(rows)
    if len(counts) != len(rows):
        raise ValueError("duplicated area in the spine count file")
    missing = [area for area in areas if area not in counts]
    if missing:
        raise ValueError(f"no spine count for: {', '.join(missing)}")
    return np.array([counts[area] for area in areas])
