"""Reversible mesopontine switch: the selector of model A.

Mutual inhibition between a sleep-promoting inhibitory population and a
wake-promoting monoaminergic population, after Phillips and Robinson (2007) as
transcribed by Skeldon, Dijk and Derks (2014), PLoS ONE 9(8):e103877, CC BY 4.0,
equations (5) and (6) and Table 1, column "PR". Potentials are in mV, rates in
s^-1, time constants in s.

Two departures from the published model, both deliberate:

1. The homeostatic and circadian components, equation (7), are left out. They
   drive the twenty-four hour sleep cycle, which this project does not model. The
   drive to the inhibitory population is instead an exogenous input, which is
   exactly how the article uses it when locating the bifurcations. This removes
   six parameters (chi, mu, nu_vh, nu_vc, omega, alpha) rather than leaving them
   free.
2. A lesion is a reduction of nu_mv alone. The system only ever sees the product
   nu_mv * q_max, so reducing either factor gives the same thresholds; this was
   checked numerically to zero difference. One factor is therefore enough, and
   nu_mv is the one named in the lesion literature.

Nothing here is fitted. Every default is the published value.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

__all__ = ["MesopontineSwitch", "SwitchParameters", "SwitchState"]

_EXP_LIMIT = 700.0  # beyond this, exp overflows a float64


@dataclass(frozen=True)
class SwitchParameters:
    """Table 1 of Skeldon et al. (2014), column "PR"."""

    q_max: float = 100.0  # s^-1, maximum firing rate
    theta: float = 10.0  # mV, firing threshold
    sigma: float = 3.0  # mV, firing sensitivity
    nu_vm: float = 2.1  # mV s, monoaminergic -> inhibitory
    nu_mv: float = 1.8  # mV s, inhibitory -> monoaminergic
    tau_v: float = 10.0  # s
    tau_m: float = 10.0  # s
    drive_m: float = 1.3  # mV, constant drive to the monoaminergic population

    def __post_init__(self) -> None:
        if self.sigma <= 0:
            raise ValueError("sigma must be positive")
        if self.q_max <= 0:
            raise ValueError("q_max must be positive")
        if self.tau_v <= 0 or self.tau_m <= 0:
            raise ValueError("time constants must be positive")
        if self.nu_vm < 0 or self.nu_mv < 0:
            raise ValueError("coupling strengths are defined positive")


@dataclass
class SwitchState:
    """Mean somatic potentials of the two populations, in mV."""

    v_v: np.ndarray  # inhibitory, sleep-promoting
    v_m: np.ndarray  # monoaminergic, wake-promoting

    def copy(self) -> SwitchState:
        return SwitchState(np.array(self.v_v, copy=True), np.array(self.v_m, copy=True))


class MesopontineSwitch:
    """The switch itself: dynamics, equilibria and bifurcation thresholds."""

    def __init__(self, parameters: SwitchParameters | None = None) -> None:
        self.parameters = parameters or SwitchParameters()

    # --- firing ---------------------------------------------------------

    def firing_rate(self, v: np.ndarray | float) -> np.ndarray:
        """Equation (5), guarded against overflow for strongly negative v."""
        p = self.parameters
        x = np.clip(-(np.asarray(v, dtype=float) - p.theta) / p.sigma, None, _EXP_LIMIT)
        return p.q_max / (1.0 + np.exp(x))

    def firing_slope(self, v: np.ndarray | float) -> np.ndarray:
        """dQ/dV of the logistic, written from Q to stay accurate in the tails."""
        q = self.firing_rate(v)
        return (
            q
            * (self.parameters.q_max - q)
            / (self.parameters.sigma * self.parameters.q_max)
        )

    # --- dynamics -------------------------------------------------------

    def step(
        self, state: SwitchState, drive_v: np.ndarray | float, dt: float
    ) -> SwitchState:
        """One explicit Euler step of equation (6)."""
        if dt <= 0:
            raise ValueError("dt must be positive")
        p = self.parameters
        d_v = (
            -p.nu_vm * self.firing_rate(state.v_m)
            + np.asarray(drive_v, dtype=float)
            - state.v_v
        ) / p.tau_v
        d_m = (-p.nu_mv * self.firing_rate(state.v_v) + p.drive_m - state.v_m) / p.tau_m
        return SwitchState(state.v_v + dt * d_v, state.v_m + dt * d_m)

    def settle(
        self,
        drive_v: np.ndarray | float,
        *,
        state: SwitchState | None = None,
        duration: float = 600.0,
        dt: float = 0.01,
    ) -> SwitchState:
        """Integrate to equilibrium. Sixty time constants by default."""
        if duration <= 0:
            raise ValueError("duration must be positive")
        if state is None:
            shape = np.shape(drive_v)
            state = SwitchState(np.zeros(shape), np.zeros(shape))
        else:
            state = state.copy()
        for _ in range(round(duration / dt)):
            state = self.step(state, drive_v, dt)
        return state

    def is_awake(self, state: SwitchState) -> np.ndarray:
        """Wake is the branch on which the monoaminergic population dominates.

        A share of q_max would be the wrong cut. The monoaminergic potential
        cannot exceed drive_m, 1.3 mV, which sits far below theta, so its rate
        never approaches the maximum: at drive_m it reaches 5.2 s^-1, about five
        percent of q_max. Measured in the middle of the bistable range, at
        D_v = 2 mV, the two branches are (Q_v, Q_m) = (0.35, 4.28) for wake and
        (5.82, 0.17) for sleep. Comparing the two rates separates them by more
        than a factor of ten on either branch and introduces no free threshold.
        """
        return self.firing_rate(state.v_m) > self.firing_rate(state.v_v)

    # --- bifurcations ---------------------------------------------------

    def _stability_residual(self, v_v: np.ndarray, drive_m: float) -> np.ndarray:
        """Zero at a saddle-node of the fast subsystem."""
        p = self.parameters
        v_m = -p.nu_mv * self.firing_rate(v_v) + drive_m
        return p.nu_vm * p.nu_mv * self.firing_slope(v_m) * self.firing_slope(v_v) - 1.0

    def drive_at(
        self, v_v: np.ndarray | float, drive_m: float | None = None
    ) -> np.ndarray:
        """The drive D_v that holds the inhibitory population at v_v."""
        p = self.parameters
        drive_m = p.drive_m if drive_m is None else drive_m
        v_v = np.asarray(v_v, dtype=float)
        v_m = -p.nu_mv * self.firing_rate(v_v) + drive_m
        return v_v + p.nu_vm * self.firing_rate(v_m)

    def saddle_nodes(
        self,
        drive_m: float | None = None,
        *,
        bounds: tuple[float, float] = (-250.0, 60.0),
        points: int = 200_001,
        refinements: int = 60,
    ) -> np.ndarray:
        """Potentials where the number of equilibria changes.

        Sign changes of the residual are located on a grid, then bisected. The
        grid must be fine enough not to step over a pair of roots; the default
        spacing is about 1.5 microvolt.
        """
        lo, hi = bounds
        if not hi > lo:
            raise ValueError("bounds must be increasing")
        drive_m = self.parameters.drive_m if drive_m is None else drive_m
        grid = np.linspace(lo, hi, points)
        residual = self._stability_residual(grid, drive_m)
        crossings = np.flatnonzero(np.diff(np.signbit(residual)))
        left, right = grid[crossings], grid[crossings + 1]
        for _ in range(refinements):
            middle = 0.5 * (left + right)
            same = np.signbit(self._stability_residual(middle, drive_m)) == np.signbit(
                self._stability_residual(left, drive_m)
            )
            left = np.where(same, middle, left)
            right = np.where(same, right, middle)
        return 0.5 * (left + right)

    def bistability_window(
        self, drive_m: float | None = None
    ) -> tuple[float, float] | None:
        """(D_v^-, D_v^+), the drives bounding the bistable range, or None.

        With the published parameters these are 1.45 and 2.46 mV.
        """
        nodes = self.saddle_nodes(drive_m)
        if nodes.size < 2:
            return None
        drives = np.sort(self.drive_at(nodes, drive_m))
        return float(drives[0]), float(drives[-1])

    def is_bistable(self, drive_m: float | None = None) -> bool:
        return self.bistability_window(drive_m) is not None

    # --- lesion ---------------------------------------------------------

    def lesioned(self, fraction: float) -> MesopontineSwitch:
        """A switch whose inhibitory projection is weakened by `fraction`.

        `fraction` is the share of the projection removed, so 0 returns the
        intact switch and 1 abolishes the inhibition altogether.
        """
        if not 0.0 <= fraction <= 1.0:
            raise ValueError("fraction must lie in [0, 1]")
        return MesopontineSwitch(
            replace(self.parameters, nu_mv=self.parameters.nu_mv * (1.0 - fraction))
        )
