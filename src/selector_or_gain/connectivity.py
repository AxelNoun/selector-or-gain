"""Inter-areal connectivity of the macaque cortex."""

from dataclasses import dataclass
from os import PathLike

import numpy as np


@dataclass(frozen=True, eq=False)
class Connectivity:
    """Matrices are indexed [target, source], in the order of `areas`.

    `fln` is 0 for absent connections and on the diagonal. `sln` is NaN wherever
    `fln` is 0, because a laminar fraction is undefined without labeled neurons.
    `hierarchy` runs from 0 for V1 to 1 for the highest area; it can be negative.
    """

    areas: tuple[str, ...]
    fln: np.ndarray
    sln: np.ndarray
    hierarchy: np.ndarray | None

    def __post_init__(self):
        n = len(self.areas)
        if len(set(self.areas)) != n:
            raise ValueError("duplicated area names")
        if self.fln.shape != (n, n) or self.sln.shape != (n, n):
            raise ValueError(f"fln and sln must have shape ({n}, {n})")
        if self.hierarchy is not None and self.hierarchy.shape != (n,):
            raise ValueError(f"hierarchy must have shape ({n},)")
        if not np.isfinite(self.fln).all() or (self.fln < 0).any():
            raise ValueError("fln must be finite and non-negative")
        if np.diag(self.fln).any():
            raise ValueError("fln must be 0 on the diagonal")
        if not np.array_equal(np.isnan(self.sln), self.fln == 0):
            raise ValueError("sln must be NaN exactly where fln is 0")
        if (self.sln < 0).any() or (self.sln > 1).any():
            raise ValueError("sln must lie between 0 and 1")
        if self.hierarchy is not None and not np.isfinite(self.hierarchy).all():
            raise ValueError("hierarchy must be finite")


def load_connectivity(path: str | PathLike) -> Connectivity:
    """Load the archive written by data/build_connectivity.py."""
    with np.load(path, allow_pickle=False) as archive:
        arrays = {
            name: archive[name]
            for name in ("fln", "sln", "hierarchy")
            if name in archive
        }
        areas = tuple(archive["areas"].tolist())
    for array in arrays.values():
        array.setflags(write=False)
    return Connectivity(areas, arrays["fln"], arrays["sln"], arrays.get("hierarchy"))
