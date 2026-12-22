"""Parameters of Klatzmann et al. (2025), Table S1, with one documented exception.

Units: s, Hz, pA.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Parameters:
    tau_nmda: float = 0.060
    tau_ampa: float = 0.002
    tau_gaba: float = 0.005
    tau_r: float = 0.002

    gamma_nmda: float = 1.282
    gamma_ampa: float = 2.0
    gamma_gaba: float = 2.0

    kappa_sup: float = 0.0
    kappa_dp: float = 0.8
    kappa_local: float = 0.91
    rho_sup: float = 1.0
    rho_dp: float = 0.015

    z_e_min: float = 0.6
    z_i_min: float = 0.218

    g_ee_nmda_local: float = 480.0
    g_ee_ampa_local: float = 4800.0
    g_ie_nmda_local: float = 10.0
    g_ei_gaba: float = -8800.0
    g_ii_gaba: float = -120.0

    g_e_nmda: float = 1500.0
    g_e_ampa: float = 15000.0
    # Ten times the values printed in Table S1 (10.5 and 105 pA), as in the authors'
    # code. The printed values ignite the whole cortex; see docs/decisions.md.
    g_i_nmda: float = 105.0
    g_i_ampa: float = 1050.0
    b1: float = 0.3
    dendritic_maximum: float = 300.0
    # Equation 16 saturates the summed long-range current, equation 20 each receptor.
    saturate_receptors_separately: bool = False

    i_bg_e: float = 329.4
    i_bg_i: float = 260.0

    a: float = 0.135
    b: float = 54.0
    d: float = 0.308
    beta: float = 0.15375
    i_threshold: float = 252.0

    # Table S1 gives the noise amplitude without a time unit. It is read as the
    # increment per step of noise_reference_dt; see docs/decisions.md.
    sigma_noise: float = 2.5
    noise_reference_dt: float = 0.0005
