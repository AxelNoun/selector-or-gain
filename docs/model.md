# Models

## Shared cortex

Models A and B use the same simulated cortex. It follows the equations of Klatzmann
et al. (2025), Cell Reports 44(3): 115372,
[doi:10.1016/j.celrep.2025.115372](https://doi.org/10.1016/j.celrep.2025.115372),
referred to as "the article". Equation numbers are those of the published STAR
Methods. Choices and deviations are explained in [decisions.md](decisions.md).

### Structure

Forty areas, each with two excitatory populations (E1, E2) and one inhibitory
population (I). `[k]` is the target area and `[l]` the source area. In every
matrix, rows are targets and columns are sources.

### Equations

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

### Parameters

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

## The brainstem of model A

Model A adds three pieces to the shared cortex: a selector that reads the cortex
and returns one weight per stream, a marking current distributed by those
weights, and a state switch that gates the marking. Their reasons are in
decisions 8 to 23 and 34 of [decisions.md](decisions.md); the free parameters
are counted in [parameter-budget.md](../predictions/parameter-budget.md).

### Reading the cortex

`brainstem/ascending.py`. The strength v_k of stream k is the total excitatory
current of population E_k (Eq. 16, in pA), taken at its maximum over the areas
that the marking does not target, the lowest quarter of the hierarchy. No
conversion is needed, because the selector uses the transfer function of the
cortex, which takes a current. A current can also be added to v_k without
passing through the cortex (`direct` in `brainstem/loop.py`); it is used for
the nociceptive input of test 5 only.

### Selector

`brainstem/selector.py`. For streams k, with j running over the others, and f
the rate function of Eq. 22:

| Quantity | Expression | Source |
| --- | --- | --- |
| Inhibitory units | I_k = f(v_k) / (1 + r sum over j of I_j), solved as a fixed point | form of Eq. 6 to 8 of Mysore and Knudsen (2012) |
| Output units | s_k = f(v_k) / (1 + lambda sum over j of I_j) | same |
| Weights | w_k = s_k / sum of s | chosen here |
| Rule of silence | no marking on a trial where the largest v_k is at or below b / a = 400 pA | chosen here, decision 20 |

The circuit of Mysore and Knudsen describes the avian optic tectum and nucleus
isthmi. Its use for the mammalian mesopontine tegmentum is an assumption of this
project. Only the form of the equations is taken from their article: their
response function and their coefficients are not used (decision 34).

### Marking

`brainstem/selection.py`, `brainstem/loop.py`. The current added to population
E_k is A w_k on the areas the vigilance current of model B targets, the 30
areas highest in the hierarchy, and zero elsewhere. It is recomputed from the
cortical currents at every integration step. A is an amplitude per population,
so that a fully selected stream receives what each population receives under
model B at the same amplitude (decision 13).

### State switch

`brainstem/switch.py`. Mutual inhibition between a sleep-promoting inhibitory
population (v) and a wake-promoting monoaminergic population (m), from Phillips
and Robinson (2007), J Biol Rhythms 22(2): 167-179,
[doi:10.1177/0748730406297512](https://doi.org/10.1177/0748730406297512), as
transcribed by Skeldon, Dijk and Derks (2014), PLoS ONE 9(8): e103877,
equations (5) and (6). The equations and values used here were read in the
second article.

| Quantity | Expression | Source |
| --- | --- | --- |
| Firing rate | Q(V) = Q_max / (1 + exp(-(V - theta) / sigma)) | Skeldon et al., Eq. 5 |
| Inhibitory population | tau_v dV_v/dt = -V_v - nu_vm Q(V_m) + D_v | Eq. 6 |
| Monoaminergic population | tau_m dV_m/dt = -V_m - nu_mv Q(V_v) + D_m | Eq. 6 |
| Awake | Q(V_m) > Q(V_v) | chosen here, decision 11 |
| Lesion of a share x | nu_mv replaced by (1 - x) nu_mv | chosen here, decision 10 |
| Gate | the marking is sent only while the switch is awake | chosen here, decision 14 |

D_v is an exogenous drive. The homeostatic and circadian terms of their
equation (7) are left out (decision 9). With the published parameters the
switch has two stable states for D_v between 1.45 and 2.46 mV; a lesion of 50%
moves that range to 3.63 to 4.56 mV.

### Parameters of model A

| Name | Value | Status | Source |
| --- | --- | --- | --- |
| a, b, d of the selector | 0.135 Hz/pA, 54 Hz, 0.308 s | shared with the cortex | Klatzmann et al., Table S1 |
| Reciprocal inhibition r | 26.5 | free | chosen here, decision 16 |
| Divisive inhibition lambda | 1 | free | chosen here, decisions 16b and 34 |
| Readout over sensory areas | maximum | free, discrete | chosen here after a measurement, decision 18 |
| Marking amplitude A | 60 pA | free | chosen here, decision 15 |
| Share of areas marked | 0.75 | shared with model B | Klatzmann et al., vigilance current; decision 13 |
| Q_max, theta, sigma | 100 s^-1, 10 mV, 3 mV | fixed | Skeldon et al., Table 1, column "PR" |
| nu_vm, nu_mv | 2.1, 1.8 mV s | fixed | same |
| tau_v, tau_m | 10, 10 s | fixed | same |
| D_m | 1.3 mV | fixed | same |

r is the smallest value, rounded up, for which the selector meets two properties
that Mysore and Knudsen report, on a range set in this project (competitor from
400 to 800 pA): the response of the reference stream falls from 90% to 10% over
at most a fifth of the range (0.200 at a reference of 500 pA), and the point of
the fall follows the reference (displacement ratio 0.96 between references of
500 and 600 pA). With r = 0 the ratio is 0. The range and the references are
conventions of this project, so r is not a measured quantity.

Variant A-prime, declared after simulation and counted apart (decision 29),
scales the GABA conductances of the cortex by one more free factor while the
switch is asleep. Test 5 adds one gain, from stimulus temperature to current, to
each model.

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
