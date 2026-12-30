"""Independent check of the reversible flip-flop model of Phillips & Robinson, as
transcribed by Skeldon, Dijk & Derks (2014), PLoS ONE 9(8):e103877 (CC BY 4.0),
equations (5)-(6) and Table 1, column "PR".

Consumes: nothing (parameters at the top, taken from Table 1 of the article).
Produces: a table on standard output: the two saddle-node bifurcation points Dv-
          and Dv+, the width of the hysteresis loop, and the bounds of Dm beyond
          which bistability disappears.
Assumption: separation of time scales (tau_j << chi), so the fast subsystem is
            taken at equilibrium; this is the assumption of the article.

Published values to reproduce: Dv- = 1.45 mV, Dv+ = 2.46 mV (Methods), and
disappearance of the hysteresis for Dm < 0.4 mV or Dm > 200 mV (legend of
Fig. 9).

No external dependency: Python >= 3.8, standard library only.

Usage: python scripts/preparation/verif_bascule_pr.py
"""

import math

Q_MAX = 100.0  # s^-1    ; Table 1, column PR
THETA = 10.0  # mV
SIGMA = 3.0  # mV
NU_VM = 2.1  # mV s    ; inhibition MA -> VLPO
NU_MV = 1.8  # mV s    ; inhibition VLPO -> MA
A_M = 1.3  # mV      ; Dm = Am, constant drive to the MA

GRID_LO, GRID_HI, GRID_N = -250.0, 60.0, 600_000
BISECT_STEPS = 60


def firing_rate(v):
    """Equation (5): sigmoid firing function."""
    x = -(v - THETA) / SIGMA
    return 0.0 if x > 700 else Q_MAX / (1.0 + math.exp(x))


def firing_slope(v):
    """dQ/dV for the logistic sigmoid."""
    q = firing_rate(v)
    return q * (Q_MAX - q) / (SIGMA * Q_MAX)


def _stability_residual(v_v, d_m):
    """Zero at a saddle-node bifurcation of the fast subsystem."""
    v_m = -NU_MV * firing_rate(v_v) + d_m
    return NU_VM * NU_MV * firing_slope(v_m) * firing_slope(v_v) - 1.0


def drive_at(v_v, d_m):
    """Dv corresponding to an equilibrium V_v, from equation (6)."""
    v_m = -NU_MV * firing_rate(v_v) + d_m
    return v_v + NU_VM * firing_rate(v_m)


def saddle_nodes(d_m):
    """The V_v at which the number of equilibria changes, by scan then bisection."""
    found, previous = [], None
    step = (GRID_HI - GRID_LO) / GRID_N
    for i in range(GRID_N + 1):
        v = GRID_LO + step * i
        f = _stability_residual(v, d_m)
        if previous is not None and (f > 0) != (previous > 0):
            lo, hi = v - step, v
            for _ in range(BISECT_STEPS):
                mid = 0.5 * (lo + hi)
                if (_stability_residual(mid, d_m) > 0) == (
                    _stability_residual(lo, d_m) > 0
                ):
                    lo = mid
                else:
                    hi = mid
            found.append(0.5 * (lo + hi))
        previous = f
    return found


if __name__ == "__main__":
    nodes = saddle_nodes(A_M)
    drives = sorted(drive_at(v, A_M) for v in nodes)
    print(f"Dm = Am = {A_M} mV")
    print(f"  Dv- = {drives[0]:.4f} mV   (published: 1.45 mV)")
    print(f"  Dv+ = {drives[-1]:.4f} mV   (published: 2.46 mV)")
    print(f"  width of the hysteresis = {drives[-1] - drives[0]:.4f} mV")
    print()
    print("Bounds of Dm (published: bistability for 0.4 mV < Dm < 200 mV)")
    for d_m in (0.3, 0.4, 0.5, 150.0, 200.0, 250.0):
        print(f"  Dm = {d_m:>6} mV -> bistable = {len(saddle_nodes(d_m)) >= 2}")
