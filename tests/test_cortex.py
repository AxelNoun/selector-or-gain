import math
from dataclasses import replace

import numpy as np
import pytest

from selector_or_gain.cortex import Cortex, Parameters, State
from selector_or_gain.cortex.model import (
    f_i_excitatory,
    f_i_inhibitory,
    rescale_fln,
    rescale_spine_count,
)

P = Parameters()
AREAS = ("a", "b", "c")
FLN = np.array([[0.0, 0.3, 0.0], [0.2, 0.0, 0.05], [0.01, 0.4, 0.0]])
SLN = np.array([[np.nan, 0.2, np.nan], [0.9, np.nan, 0.4], [1.0, 0.7, np.nan]])
CHI = np.array([0.0, 0.4, 1.0])


@pytest.fixture
def cortex():
    return Cortex(AREAS, FLN, SLN, CHI)


def random_state(rng, n_trials=2):
    e, i = (2, n_trials, 3), (n_trials, 3)
    return State(
        s_nmda=rng.uniform(0, 0.8, e),
        s_ampa=rng.uniform(0, 0.2, e),
        s_gaba=rng.uniform(0, 0.05, i),
        r_e=rng.uniform(0, 60, e),
        r_i=rng.uniform(0, 20, i),
        noise_e=rng.normal(0, 3, e),
        noise_i=rng.normal(0, 3, i),
    )


@pytest.mark.parametrize("separate", [False, True])
def test_currents_match_the_equations_written_as_sums(separate):
    p = replace(P, saturate_receptors_separately=separate)
    cortex = Cortex(AREAS, FLN, SLN, CHI, p)
    rng = np.random.default_rng(0)
    s = random_state(rng)
    external = rng.uniform(0, 20, (2, 1, 3))
    i_e, i_i = cortex.currents(s, external)

    def f(x):
        return min(max(x, 0.0), 300.0)

    for t in range(2):
        for k in range(3):
            z_e = p.z_e_min + CHI[k] * (1 - p.z_e_min)
            z_i = p.z_i_min + CHI[k] * (1 - p.z_i_min)
            sources = [m for m in range(3) if FLN[k, m] > 0]
            total = sum(FLN[k, m] ** p.b1 for m in sources)
            nmda_i = ampa_i = 0.0
            for pop in range(2):
                nmda = ampa = 0.0
                for m in sources:
                    w, sln = FLN[k, m] ** p.b1 / total, SLN[k, m]
                    sn, sa = s.s_nmda[pop, t, m], s.s_ampa[pop, t, m]
                    sup, dp = w * sln, w * (1 - sln)
                    kn, kd = p.kappa_sup, p.kappa_dp
                    rn, rd = p.rho_sup, p.rho_dp
                    nmda += (sup * kn * rn + dp * kd * rd) * sn
                    ampa += (sup * (1 - kn) * rn + dp * (1 - kd) * rd) * sa
                    nmda_i += (sup * kn * (1 - rn) + dp * kd * (1 - rd)) * sn
                    ampa_i += (
                        sup * (1 - kn) * (1 - rn) + dp * (1 - kd) * (1 - rd)
                    ) * sa
                nmda *= p.g_e_nmda * z_e
                ampa *= p.g_e_ampa * z_e
                expected = (
                    (f(nmda) + f(ampa) if separate else f(nmda + ampa))
                    + z_e * p.kappa_local * 480.0 * s.s_nmda[pop, t, k]
                    + z_e * (1 - p.kappa_local) * 4800.0 * s.s_ampa[pop, t, k]
                    - 8800.0 * s.s_gaba[t, k]
                    + s.noise_e[pop, t, k]
                    + 329.4
                    + external[pop, 0, k]
                )
                assert i_e[pop, t, k] == pytest.approx(expected, rel=1e-12)
            expected = (
                p.g_i_nmda * z_i * nmda_i
                + p.g_i_ampa * z_i * ampa_i
                + z_i * 10.0 * (s.s_nmda[0, t, k] + s.s_nmda[1, t, k])
                - 120.0 * s.s_gaba[t, k]
                + s.noise_i[t, k]
                + 260.0
            )
            assert i_i[t, k] == pytest.approx(expected, rel=1e-12)


def test_step_follows_equations_3_to_5_12_and_24(cortex):
    s = random_state(np.random.default_rng(1))
    external = np.zeros((2, 1, 3))
    dt = 1e-4
    after = cortex.step(s, external, dt, None)
    i_e, i_i = cortex.currents(s, external)
    np.testing.assert_allclose(
        (after.s_nmda - s.s_nmda) / dt,
        -s.s_nmda / 0.060 + (1 - s.s_nmda) * 1.282 * s.r_e,
    )
    np.testing.assert_allclose(
        (after.s_ampa - s.s_ampa) / dt, -s.s_ampa / 0.002 + (1 - s.s_ampa) * 2 * s.r_e
    )
    np.testing.assert_allclose(
        (after.s_gaba - s.s_gaba) / dt, -s.s_gaba / 0.005 + 2 * s.r_i
    )
    np.testing.assert_allclose(
        (after.r_e - s.r_e) / dt, (f_i_excitatory(i_e, P) - s.r_e) / 0.002
    )
    np.testing.assert_allclose(
        (after.r_i - s.r_i) / dt, (f_i_inhibitory(i_i, P) - s.r_i) / 0.002
    )
    np.testing.assert_allclose(after.noise_e, s.noise_e * (1 - dt / 0.002))


def test_f_i_curves():
    threshold = P.b / P.a
    assert f_i_excitatory(np.array(threshold), P) == pytest.approx(1 / P.d)
    x = P.a * 500 - P.b
    expected = x / (1 - math.exp(-P.d * x))
    assert f_i_excitatory(np.array(500.0), P) == pytest.approx(expected)
    assert f_i_excitatory(np.array(-1e5), P) == 0
    assert f_i_inhibitory(np.array(252.0), P) == 0
    assert f_i_inhibitory(np.array(352.0), P) == pytest.approx(15.375)


@pytest.mark.parametrize("dt", [0.0005, 0.000125])
def test_noise_has_the_documented_amplitude_at_any_step(cortex, dt):
    rng = np.random.default_rng(3)
    state = State.zeros(1000, 3)
    external = np.zeros((2, 1, 3))
    for _ in range(round(0.02 / dt)):
        state = cortex.step(state, external, dt, rng)
    q = dt / P.tau_ampa
    step = P.sigma_noise * math.sqrt(dt / P.noise_reference_dt)
    stationary = step / math.sqrt(1 - (1 - q) ** 2)
    assert state.noise_e.std() == pytest.approx(stationary, rel=0.03)
    assert abs(state.noise_e.mean()) < 0.2


def test_rest_is_a_fixed_point(cortex):
    rest = cortex.rest()
    after = cortex.step(rest, np.zeros((2, 1, 3)), 0.0005, None)
    np.testing.assert_allclose(after.r_e, rest.r_e, rtol=1e-9)
    np.testing.assert_allclose(after.s_nmda, rest.s_nmda, rtol=1e-9)


def test_rescaling():
    np.testing.assert_allclose(rescale_fln(FLN, 0.3).sum(axis=1), 1)
    np.testing.assert_array_equal(rescale_fln(FLN, 0.3) == 0, FLN == 0)
    np.testing.assert_allclose(rescale_spine_count([2, 4, 6]), [0, 0.5, 1])


def test_invalid_inputs_are_rejected():
    isolated = FLN.copy()
    isolated[0] = 0
    with pytest.raises(ValueError, match="long-range input"):
        Cortex(AREAS, isolated, SLN, CHI)
    unknown = SLN.copy()
    unknown[1, 0] = np.nan
    with pytest.raises(ValueError, match="sln"):
        Cortex(AREAS, FLN, unknown, CHI)
    with pytest.raises(ValueError, match="chi"):
        Cortex(AREAS, FLN, SLN, CHI + 0.5)
    with pytest.raises(ValueError, match="number of areas"):
        Cortex(AREAS[:2], FLN, SLN, CHI)
    with pytest.raises(ValueError, match="differ"):
        rescale_spine_count([3, 3])
    with pytest.raises(ValueError, match="finite"):
        rescale_spine_count([3, np.nan])


def test_rest_refuses_a_per_trial_current():
    """Otherwise the noise would stay common and every trial would be identical.

    The rates broadcast silently to the per-trial shape while the noise kept the
    shape of a single trial, so a sweep over several trials returned the same
    trial several times, with no variability at all.
    """
    cortex = Cortex(AREAS, FLN, SLN, CHI)
    one_trial = np.zeros((2, 1, len(AREAS)))
    assert cortex.rest(one_trial, duration=0.01).r_e.shape == (2, 1, len(AREAS))
    assert cortex.rest(0.0, duration=0.01).r_e.shape == (2, 1, len(AREAS))
    with pytest.raises(ValueError, match="single trial"):
        cortex.rest(np.zeros((2, 4, len(AREAS))), duration=0.01)


def test_repeat_gives_each_trial_its_own_noise():
    cortex = Cortex(AREAS, FLN, SLN, CHI)
    state = cortex.rest(0.0, duration=0.01).repeat(5)
    assert state.noise_e.shape == (2, 5, len(AREAS))
    stepped = cortex.step(state, 0.0, 0.0005, np.random.default_rng(0))
    assert not np.allclose(stepped.noise_e[:, 0], stepped.noise_e[:, -1])
