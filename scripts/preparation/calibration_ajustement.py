"""Fits the affine contrast to current map on the published omissions.

Consumes: calibration_grille.a<base>.txt in the directory given as argument
          (simulations, cortex alone), one file per base, each holding the
          standard output of calibration_grille.py.
Produces: a table on standard output.
Published points (Steinmetz et al. 2019, text, 39 sessions, 10 mice):
  single strong stimulus: 10.1 % of omissions
  single weak stimulus: 29.8 % of omissions
Assumption: declared, in three parts. (1) The omissions at the strong contrast
            are a rate of disengagement, independent of the stimulus, that the
            model does not have; (2) strong = 100 %, weak = 25 %; (3) omission =
            no stream ignited. Two published points for three unknowns (base,
            gain, disengagement): the base stays free, the gain is given for
            each base.

Usage: python scripts/preparation/calibration_ajustement.py DIRECTORY
       The files of DIRECTORY are written beforehand, one command per base:
       python scripts/preparation/calibration_grille.py 0 118,122,124,125,126,128,135
           > DIRECTORY/calibration_grille.a0.txt
       python scripts/preparation/calibration_grille.py 100 20,23,25,27,30,40
           > DIRECTORY/calibration_grille.a100.txt
       python scripts/preparation/calibration_grille.py 115 0,5,8,10,12,15,20
           > DIRECTORY/calibration_grille.a115.txt
       python scripts/preparation/calibration_grille.py 125 0,2,4,6,8,12,20
           > DIRECTORY/calibration_grille.a125.txt
       python scripts/preparation/calibration_grille.py 130 0,2,3,4,5,6,8,15
           > DIRECTORY/calibration_grille.a130.txt
       python scripts/preparation/calibration_grille.py 135 0,1,2,3,4,5,8
           > DIRECTORY/calibration_grille.a135.txt
       python scripts/preparation/calibration_grille.py 140 0,0.5,1,2,3,5
           > DIRECTORY/calibration_grille.a140.txt
"""

import re
import sys
from pathlib import Path

import numpy as np

DIRECTORY = Path(sys.argv[1])
OMISSION_STRONG, OMISSION_WEAK = 0.101, 0.298
WEAK_CONTRAST = 25.0
target = 1.0 - (OMISSION_WEAK - OMISSION_STRONG) / (1.0 - OMISSION_STRONG)
print(f"detection aimed at for the weak contrast, disengagement excluded: {target:.3f}")
print(
    " base (pA) | gap giving the target | gain (pA per point) | 25 points | 100 % |"
    " detection at zero contrast"
)
for f in sorted(
    DIRECTORY.glob("calibration_grille.a*.txt"),
    key=lambda p: int(re.search(r"a(\d+)", p.name)[1]),
):
    rows = [
        re.match(r"\s*(\d+) \|\s*([\d.]+) \|\s*([\d.]+) \|", line)
        for line in f.read_text(encoding="utf-8").splitlines()
    ]
    points = sorted((float(m[2]), float(m[3])) for m in rows if m)
    base = float(re.search(r"a(\d+)", f.name)[1])
    e, d = np.array([p[0] for p in points]), np.array([p[1] for p in points])
    zero = (
        f"{d[0]:.2f}"
        if e[0] == 0
        else "0.00 (measured at 0 pA)"
        if base == 0
        else "not measured"
    )
    if d.min() > target or d.max() < target:
        print(
            f" {base:9.0f} | target outside the measured range"
            f" ({d.min():.2f} to {d.max():.2f}) | detection at zero contrast: {zero}"
        )
        continue
    i = int(np.argmax(d >= target))
    gap = (
        e[i]
        if i == 0
        else e[i - 1] + (target - d[i - 1]) * (e[i] - e[i - 1]) / (d[i] - d[i - 1])
    )
    gain = gap / WEAK_CONTRAST
    print(
        f" {base:9.0f} | {gap:22.1f} | {gain:19.3f} | {gap:6.1f} pA |"
        f" {base + 100 * gain:5.0f} pA | {zero}"
    )
