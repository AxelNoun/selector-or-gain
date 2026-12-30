"""Effect of a lesion of the effector population of the MPTA on the induction
threshold Dv+, in the model of Phillips & Robinson (parameters of Table 1, "PR",
of Skeldon, Dijk & Derks 2014, PLoS ONE 9(8):e103877, CC BY).

Consumes: nothing (parameters at the top).
Produces: a table on standard output: Dv- and Dv+ as a function of the fraction
          of neurons destroyed, for the two defensible translations of a lesion.
Assumption: correspondence: the MPTA is population v, promoting anaesthesia and
            sleep, functional homologue of the VLPO. Based on Baron et al. 2022
            ("when excited, render the animal anesthetic") and Lanir-Azaria et
            al. 2018 (lesions increase the time spent awake).
            Simulation: separation of time scales (tau_j << chi), so the fast
            subsystem is taken at equilibrium.

Two translations of a lesion:
  A. reduction of the weight nu_mv with which v inhibits m;
  B. reduction of Q_max of population v alone (fewer neurons, hence less total
     firing possible).
Correction of 2026-12-22, verified by running this script: they are
ALGEBRAICALLY IDENTICAL. nu_mv and Q_max_v appear only through their product, in
the output v -> m and in its derivative; the sigmoid is not shifted, only
scaled. The two tables below are therefore the same computation, and a 30%
lesion gives Dv+ = 143.8% of control whichever translation is retained. An
earlier comment stated the opposite.

No external dependency: Python >= 3.8, standard library only.

Usage: python scripts/preparation/lesion_mpta.py
"""

import math

Q_MAX = 100.0  # s^-1    ; Table 1, column PR
THETA = 10.0  # mV
SIGMA = 3.0  # mV
NU_VM = 2.1  # mV s    ; inhibition m -> v
NU_MV = 1.8  # mV s    ; inhibition v -> m
A_M = 1.3  # mV      ; Dm, constant drive to the wake population

GRID_LO, GRID_HI, GRID_N = -250.0, 60.0, 600_000
BISECT_STEPS = 60
LESIONS = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7)


def firing_rate(v, q_max=Q_MAX):
    x = -(v - THETA) / SIGMA
    return 0.0 if x > 700 else q_max / (1.0 + math.exp(x))


def firing_slope(v, q_max=Q_MAX):
    q = firing_rate(v, q_max)
    return q * (q_max - q) / (SIGMA * q_max) if q_max > 0 else 0.0


def saddle_nodes(nu_mv=NU_MV, q_max_v=Q_MAX):
    """The Dv at which the number of equilibria of the fast subsystem changes."""

    def residual(v_v):
        v_m = -nu_mv * firing_rate(v_v, q_max_v) + A_M
        return nu_mv * NU_VM * firing_slope(v_m) * firing_slope(v_v, q_max_v) - 1.0

    def drive_at(v_v):
        v_m = -nu_mv * firing_rate(v_v, q_max_v) + A_M
        return v_v + NU_VM * firing_rate(v_m)

    found, previous = [], None
    step = (GRID_HI - GRID_LO) / GRID_N
    for i in range(GRID_N + 1):
        v_v = GRID_LO + step * i
        f = residual(v_v)
        if previous is not None and (f > 0) != (previous > 0):
            lo, hi = v_v - step, v_v
            for _ in range(BISECT_STEPS):
                mid = 0.5 * (lo + hi)
                if (residual(mid) > 0) == (residual(lo) > 0):
                    lo = mid
                else:
                    hi = mid
            found.append(drive_at(0.5 * (lo + hi)))
        previous = f
    return sorted(found)


def report(title, kwargs_of):
    print(title)
    print(f"{'lesion':>7} {'Dv-':>9} {'Dv+':>9} {'Dv+ / control':>14}")
    base = None
    for frac in LESIONS:
        drives = saddle_nodes(**kwargs_of(frac))
        if len(drives) < 2:
            print(f"{frac:>6.0%}   no bistability")
            continue
        if base is None:
            base = drives[-1]
        print(
            f"{frac:>6.0%} {drives[0]:>9.4f} {drives[-1]:>9.4f}"
            f" {100 * drives[-1] / base:>13.1f}%"
        )
    print()


if __name__ == "__main__":
    report(
        "A. Lesion = reduction of the weight nu_mv (v -> m)",
        lambda f: {"nu_mv": NU_MV * (1 - f)},
    )
    report(
        "B. Lesion = reduction of Q_max of population v",
        lambda f: {"q_max_v": Q_MAX * (1 - f)},
    )
