"""By how much must the DOSE be raised to obtain +43.8% on the drive Dv?

Consumes: nothing.
Produces: a table on standard output.
Assumption: the answer depends entirely on the assumed form of the dose -> drive
            relation. Occupancy model: drive(C) = Dmax * C^n / (EC50^n + C^n),
            dose proportional to C. The reference occupancy x0 = C0/EC50 is
            fixed and the dose factor that multiplies the drive by 1.438 is
            sought.

Usage: python scripts/preparation/sensibilite_dose_drive.py
"""

TARGET = 1.438  # Dv+ at 30% lesion, relative to control


def dose_factor(x0, n):
    # relative drive r(x) = x^n/(1+x^n), normalised by r(x0)
    r0 = x0**n / (1 + x0**n)
    r1 = TARGET * r0
    if r1 >= 1.0:
        return None  # saturation: the drive cannot be reached
    x1 = (r1 / (1 - r1)) ** (1.0 / n)
    return x1 / x0


print("Factor of DOSE increase required for +43.8% of drive")
print(f"{'occupancy C0/EC50':>20} | " + " | ".join(f"n={n}" for n in (1, 1.5, 2, 3)))
for x0 in (0.1, 0.25, 0.5, 1.0, 2.0, 4.0):
    cells = []
    for n in (1, 1.5, 2, 3):
        f = dose_factor(x0, n)
        cells.append("  satur." if f is None else f"{f:6.2f}x")
    print(f"{x0:>20.2f} | " + " | ".join(cells))
print()
print("Measurement to reproduce: 1.47x (etomidate), 1.36x (propofol)")
print("Linear regime (C << EC50, n=1): dose factor = drive factor = 1.438x")
