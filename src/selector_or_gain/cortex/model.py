"""Dynamics of the cortical model, equations 3 to 24 of Klatzmann et al. (2025).

Arrays end with the area axis. Trials, when present, are the first axis, so that
independent trials are integrated together.
"""

from dataclasses import dataclass, fields

import numpy as np
from scipy.special import exprel

from selector_or_gain.cortex.parameters import Parameters


@dataclass
class State:
    s_nmda: np.ndarray  # (2, trials, areas), populations E1 and E2
    s_ampa: np.ndarray  # (2, trials, areas)
    s_gaba: np.ndarray  # (trials, areas)
    r_e: np.ndarray  # (2, trials, areas)
    r_i: np.ndarray  # (trials, areas)
    noise_e: np.ndarray  # (2, trials, areas)
    noise_i: np.ndarray  # (trials, areas)

    @classmethod
    def zeros(cls, n_trials: int, n_areas: int) -> "State":
        def e():
            return np.zeros((2, n_trials, n_areas))

        def i():
            return np.zeros((n_trials, n_areas))

        return cls(e(), e(), i(), e(), i(), e(), i())

    def repeat(self, n_trials: int) -> "State":
        """Copy a single-trial state over n_trials trials."""
        return State(
            *(np.repeat(getattr(self, f.name), n_trials, axis=-2) for f in fields(self))
        )


@dataclass(frozen=True)
class Recording:
    time: np.ndarray  # (samples,), s
    r_e: np.ndarray  # (samples, 2, trials, recorded areas), Hz


def dendritic(x: np.ndarray, maximum: float) -> np.ndarray:
    """Equation 17."""
    return np.clip(x, 0.0, maximum)


def f_i_excitatory(current: np.ndarray, p: Parameters) -> np.ndarray:
    """Equation 22, written with exprel to stay finite where a * I equals b."""
    with np.errstate(over="ignore"):
        return 1.0 / (p.d * exprel(-p.d * (p.a * current - p.b)))


def f_i_inhibitory(current: np.ndarray, p: Parameters) -> np.ndarray:
    """Equation 23."""
    return p.beta * np.maximum(current - p.i_threshold, 0.0)


def rescale_spine_count(spine_count: np.ndarray) -> np.ndarray:
    """Rescale spine counts to [0, 1] (unnumbered equation before equation 6)."""
    x = np.asarray(spine_count, dtype=float)
    if not np.all(np.isfinite(x)):
        raise ValueError("spine counts must be finite")
    if x.max() == x.min():
        raise ValueError("spine counts must differ between areas")
    return (x - x.min()) / (x.max() - x.min())


def rescale_fln(fln: np.ndarray, b1: float) -> np.ndarray:
    """Equation 13. Rows are targets, columns are sources."""
    powered = np.where(fln > 0, np.power(fln, b1), 0.0)
    total = powered.sum(axis=1, keepdims=True)
    if np.any(total == 0):
        raise ValueError("every area needs at least one long-range input")
    return powered / total


class Cortex:
    """Cortical areas coupled by FLN and SLN, both (target, source) matrices."""

    def __init__(
        self,
        areas: tuple[str, ...],
        fln: np.ndarray,
        sln: np.ndarray,
        chi: np.ndarray,
        parameters: Parameters | None = None,
    ):
        p = parameters or Parameters()
        n = len(areas)
        fln = np.asarray(fln, dtype=float)
        sln = np.asarray(sln, dtype=float)
        chi = np.asarray(chi, dtype=float)
        if fln.shape != (n, n) or sln.shape != (n, n) or chi.shape != (n,):
            raise ValueError("fln, sln and chi must match the number of areas")
        if not np.all(np.isfinite(fln)) or np.any(fln < 0):
            raise ValueError("fln must be finite and non-negative")
        if not np.all(np.isfinite(sln[fln > 0])):
            raise ValueError("sln must be known for every existing connection")
        if np.any((chi < 0) | (chi > 1)):
            raise ValueError("chi must lie in [0, 1]")

        self.areas = tuple(areas)
        self.parameters = p
        self.z_e = p.z_e_min + chi * (1 - p.z_e_min)  # equation 6
        self.z_i = p.z_i_min + chi * (1 - p.z_i_min)  # equation 11

        w = rescale_fln(fln, p.b1)
        sup = w * np.where(fln > 0, sln, 0.0)
        dp = w - sup
        z_e = self.z_e[:, None]
        z_i = self.z_i[:, None]
        # Equations 14, 15, 18 and 19, transposed for (trials, areas) @ (areas, areas).
        self._e_nmda = (
            p.g_e_nmda
            * z_e
            * (sup * p.kappa_sup * p.rho_sup + dp * p.kappa_dp * p.rho_dp)
        ).T
        self._e_ampa = (
            p.g_e_ampa
            * z_e
            * (sup * (1 - p.kappa_sup) * p.rho_sup + dp * (1 - p.kappa_dp) * p.rho_dp)
        ).T
        self._i_nmda = (
            p.g_i_nmda
            * z_i
            * (sup * p.kappa_sup * (1 - p.rho_sup) + dp * p.kappa_dp * (1 - p.rho_dp))
        ).T
        self._i_ampa = (
            p.g_i_ampa
            * z_i
            * (
                sup * (1 - p.kappa_sup) * (1 - p.rho_sup)
                + dp * (1 - p.kappa_dp) * (1 - p.rho_dp)
            )
        ).T

    def index(self, area: str) -> int:
        return self.areas.index(area)

    def currents(
        self, state: State, external_e: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray]:
        """Total currents, equations 16, 20 and 21."""
        p = self.parameters
        nmda_e = state.s_nmda @ self._e_nmda
        ampa_e = state.s_ampa @ self._e_ampa
        if p.saturate_receptors_separately:
            long_range_e = dendritic(nmda_e, p.dendritic_maximum) + dendritic(
                ampa_e, p.dendritic_maximum
            )
        else:
            long_range_e = dendritic(nmda_e + ampa_e, p.dendritic_maximum)
        nmda = state.s_nmda.sum(axis=0)
        ampa = state.s_ampa.sum(axis=0)
        i_e = (
            long_range_e
            + self.z_e
            * (
                p.kappa_local * p.g_ee_nmda_local * state.s_nmda
                + (1 - p.kappa_local) * p.g_ee_ampa_local * state.s_ampa
            )
            + p.g_ei_gaba * state.s_gaba
            + state.noise_e
            + p.i_bg_e
            + external_e
        )
        i_i = (
            nmda @ self._i_nmda
            + ampa @ self._i_ampa
            + self.z_i * p.g_ie_nmda_local * nmda
            + p.g_ii_gaba * state.s_gaba
            + state.noise_i
            + p.i_bg_i
        )
        return i_e, i_i

    def step(
        self,
        state: State,
        external_e: np.ndarray,
        dt: float,
        rng: np.random.Generator | None,
    ) -> State:
        """One explicit Euler step. Without a generator the noise only decays."""
        p = self.parameters
        i_e, i_i = self.currents(state, external_e)
        noise_e = state.noise_e * (1 - dt / p.tau_ampa)
        noise_i = state.noise_i * (1 - dt / p.tau_ampa)
        if rng is not None:
            amplitude = p.sigma_noise * np.sqrt(dt / p.noise_reference_dt)
            noise_e = noise_e + amplitude * rng.standard_normal(noise_e.shape)
            noise_i = noise_i + amplitude * rng.standard_normal(noise_i.shape)
        return State(
            s_nmda=state.s_nmda
            + dt
            * (
                -state.s_nmda / p.tau_nmda
                + (1 - state.s_nmda) * p.gamma_nmda * state.r_e
            ),
            s_ampa=state.s_ampa
            + dt
            * (
                -state.s_ampa / p.tau_ampa
                + (1 - state.s_ampa) * p.gamma_ampa * state.r_e
            ),
            s_gaba=state.s_gaba
            + dt * (-state.s_gaba / p.tau_gaba + p.gamma_gaba * state.r_i),
            r_e=state.r_e + dt / p.tau_r * (f_i_excitatory(i_e, p) - state.r_e),
            r_i=state.r_i + dt / p.tau_r * (f_i_inhibitory(i_i, p) - state.r_i),
            noise_e=noise_e,
            noise_i=noise_i,
        )

    def rest(
        self, constant_e: np.ndarray | float = 0.0, duration: float = 5.0, dt=0.0005
    ) -> State:
        """Noise-free state reached from zero activity under a constant input.

        `constant_e` must describe a single trial. A per-trial current would be
        broadcast into the rates while the noise stayed common to every trial, so
        the trials would then evolve identically: call `repeat` on the result
        instead, which is what gives each trial its own noise.
        """
        shape = np.shape(constant_e)
        if len(shape) >= 2 and shape[-2] != 1:
            raise ValueError(
                "constant_e must hold a single trial; call repeat on the result"
            )
        external = np.zeros((2, 1, len(self.areas))) + constant_e
        state = State.zeros(1, len(self.areas))
        for _ in range(round(duration / dt)):
            state = self.step(state, external, dt, None)
        return state
