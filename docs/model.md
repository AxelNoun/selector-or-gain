# Shared cortical model

Models A and B use the same simulated cortex. It follows the equations of Klatzmann
et al. (2025), Cell Reports 44(3): 115372,
[doi:10.1016/j.celrep.2025.115372](https://doi.org/10.1016/j.celrep.2025.115372),
referred to as "the article". Equation numbers are those of the published STAR
Methods. Choices and deviations are explained in [decisions.md](decisions.md).

## Structure

Forty areas, each with two excitatory populations (E1, E2) and one inhibitory
population (I). `[k]` is the target area and `[l]` the source area. In every
matrix, rows are targets and columns are sources.

## Equations

| Quantity | Expression | Source |
| --- | --- | --- |
| NMDA gating | ds/dt = -s/tau_NMDA + (1 - s) gamma_NMDA r_E | Eq. 3 |
| AMPA gating | ds/dt = -s/tau_AMPA + (1 - s) gamma_AMPA r_E | Eq. 4 |
| GABA gating | ds/dt = -s/tau_GABA + gamma_GABA r_I | Eq. 5 |
| Rescaled spine count | chi = (x - x_min) / (x_max - x_min) | before Eq. 6 |
| Excitatory gradient | z_E = z_min + chi (1 - z_min) | Eq. 6 |
| Local NMDA on E_i | z_E kappa_local G_EE_NMDA s_NMDA(E_i) | Eq. 7 |
| Local AMPA on E_i | z_E (1 - kappa_local) G_EE_AMPA s_AMPA(E_i) | Eq. 8 |
| Local GABA on E_i | g_EI s_GABA | Eq. 9 |
| Local NMDA on I | z_I G_IE_NMDA (s_NMDA(E1) + s_NMDA(E2)) | Eq. 10 |
| Gradient on I | z_I = z_I_min + chi (1 - z_I_min) | Eq. 11 |
| Noise | Ornstein-Uhlenbeck process with time constant tau_AMPA | Eq. 12 |
| Connection weight | w[k,l] = FLN[k,l]^b1 / sum over l of FLN[k,l]^b1 | Eq. 13 |
| Long-range NMDA on E_i | G_E_NMDA z_E sum w (SLN kappa_sup rho_sup + (1 - SLN) kappa_dp rho_dp) s_NMDA | Eq. 14 |
| Long-range AMPA on E_i | as Eq. 14 with G_E_AMPA, (1 - kappa) and s_AMPA | Eq. 15 |
| Dendritic saturation | F(x) = x limited to 0 to 300 pA | Eq. 16, 17 |
| Long-range NMDA on I | as Eq. 14 with G_I_NMDA, z_I and (1 - rho) | Eq. 18 |
| Long-range AMPA on I | as Eq. 15 with G_I_AMPA, z_I and (1 - rho) | Eq. 19 |
| Total current on E_i | F(long-range) + local + GABA + noise + background + stimulus + vigilance | Eq. 16, 20 |
| Total current on I | long-range + local + GABA + noise + background | Eq. 21 |
| Rate function of E | (a I - b) / (1 - exp(-d (a I - b))) | Eq. 22 |
| Rate function of I | beta (I - I_th) above I_th, otherwise 0 | Eq. 23 |
| Firing rate | tau_r dr/dt = -r + f(I) | Eq. 24 |

E1 projects to E1 and E2 to E2 in other areas. The gating variables that drive I in
equations 18 and 19 are summed over E1 and E2. The article leaves this index
implicit; the sum is taken from the authors' code.

## Parameters

All values come from Table S1 of the article unless the last column says otherwise.

| Name in `Parameters` | Value | Note |
| --- | --- | --- |
| tau_nmda, tau_ampa, tau_gaba, tau_r | 60, 2, 5, 2 ms | |
| gamma_nmda, gamma_ampa, gamma_gaba | 1.282, 2, 2 | |
| kappa_sup, kappa_dp, kappa_local | 0, 0.8, 0.91 | NMDA fraction |
| rho_sup, rho_dp | 1, 0.015 | fraction targeting E |
| z_e_min, z_i_min | 0.6, 0.218 | |
| g_ee_nmda_local, g_ee_ampa_local | 480, 4800 pA | |
| g_ie_nmda_local | 10 pA | |
| g_ei_gaba, g_ii_gaba | -8800, -120 pA | |
| g_e_nmda, g_e_ampa | 1500, 15000 pA | |
| **g_i_nmda, g_i_ampa** | **105, 1050 pA** | **Table S1 prints 10.5 and 105 pA; decision 1** |
| b1 | 0.3 | |
| dendritic_maximum | 300 pA | Eq. 17 |
| i_bg_e, i_bg_i | 329.4, 260 pA | |
| a, b, d | 0.135 Hz/pA, 54 Hz, 0.308 s | |
| beta, i_threshold | 0.15375 Hz/pA, 252 pA | printed as "153,75Hz/nA" and "252Hz" |
| sigma_noise | 2.5 pA | per 0.5 ms step; decision 2 |

Table S1 also lists G_0 = 215 pA, g_NMDA = 1000 pA and g_AMPA = 10000 pA. No equation
of the article uses them, and neither does this implementation.

## Vigilance, the brainstem of model B

`brainstem/vigilance.py` adds one constant current to E1 and E2 of the 30 areas (75%)
highest in the hierarchy (article, "Description of noise, background and vigilance
currents"). The article gives no amplitude. Here the amplitude is a free variable,
zero by default.

In this project, "gain" means this global additive current, shared by all streams. It
is not a multiplicative change of the rate function. The neuromodulatory current of
Dehaene and Changeux (2005) is also additive.

Assigning this current to the brainstem is a choice of this project. The article
never mentions the brainstem. Dehaene and Changeux relate their current to
cholinergic, noradrenergic and serotoninergic nuclei of the brainstem, basal
forebrain and hypothalamus.

## Detection task

| Element | Value | Source |
| --- | --- | --- |
| Stimulus | 50 ms, on E1 of V1 | article, "Application of external stimuli" |
| Hit | mean E1 rate in 9/46d above 15 Hz over the last 500 ms | article, temporal generalization |
| Baseline before onset | 200 ms | chosen here |
| End of trial | 1000 ms after onset | chosen here |
| Initial state | noise-free rest state | as in the authors' code |
| Integration | explicit Euler, 0.5 ms | step from the authors' code |

## Data

FLN, SLN and the hierarchy come from `data/build_connectivity.py`. Spine counts are
read from `data/raw/spine_counts.csv` (columns `area`, `spine_count`). See
[data/README.md](../data/README.md) for sources and licenses.
