# Modelling decisions

"The article" is Klatzmann et al. (2025), doi:10.1016/j.celrep.2025.115372. "The
authors' code" is `ulyssek/atoum` on GitHub, commit `8cff5b8`, which has no license:
it was read and run for comparison, and none of it is copied here.

Rule: the article prevails. The authors' code fills what the article leaves out, and
overrides it only in decision 1. No parameter was adjusted to approach a published
result.

Rates below come from `scripts/sensitivity_detection.py` (200 trials per intensity,
seed 2) unless stated otherwise. Brackets are 95% Wilson intervals. These comparisons
are exploratory: they describe the model and are not hypothesis tests.

## 1. Long-range inhibition is ten times the printed value (2026-12-22)

Table S1 prints G_I_NMDA = 10.5 pA and G_I_AMPA = 105 pA. The authors' code uses 105
and 1050 pA. We use the values of the code.

Reason: with the printed values the model does not show the regime described in the
article. After a 250 pA stimulus, V1 stays at 46.9 Hz until the end of the trial and
every trial is a hit (1.00 [0.98, 1.00]), whereas the article reports that V1 returns
to baseline and that sustained activity is restricted to association areas. With the
values of the code, V1 returns to 0.03 Hz. A misprint in the table is the likely
explanation; the authors have not confirmed it.

This was found by comparing noise-free trajectories, not by searching parameters.

## 2. Noise amplitude (2026-12-22)

Equation 12 and Table S1 give 2.5 pA without a time unit. The authors' code adds 2.5
pA times a standard normal draw at each 0.5 ms step. We scale this increment with the
square root of the step, so that the process does not depend on it. The stationary
standard deviation is 3.78 pA at 0.5 ms.

## 3. Saturation of long-range input (2026-12-22)

Equation 16 applies F to the sum of NMDA and AMPA currents, equation 20 to each of
them. We follow equation 16, as the authors' code does. Equation 20 gives a rate of
0.66 [0.59, 0.72] at 250 pA instead of 0.54 [0.47, 0.60], and 0.83 [0.77, 0.87]
instead of 0.71 [0.64, 0.76] at 400 pA.

The authors' code also limits the long-range input of I to 0 to 300 pA. The article
does not mention it and it is not applied here. This input is never negative, and its
maximum over 60 trials at 500 pA was 30.6 pA, far from the limit.

## 4. Spine count gradient (2026-12-22)

The article rescales counts to the range 0 to 1. The authors' code divides by the
maximum. We follow the article. The rule of the code lowers the detection rate to
0.28 [0.22, 0.35] at 250 pA and 0.51 [0.44, 0.58] at 400 pA.

## 5. Local coupling (2026-12-22)

The article prints rounded values (0.91, 480 and 4800 pA). The authors' code uses
0.90909, 484 and 4840 pA. We keep the printed values. The unrounded ones raise the
rate to 0.74 [0.67, 0.79] at 250 pA and 0.89 [0.84, 0.93] at 400 pA. A 1% change in
coupling therefore moves the curve by more than the sampling error of 200 trials.

## 6. Integration step and trial timing (2026-12-22)

The article gives neither the step nor the trial duration. We use explicit Euler with
0.5 ms, the step of the authors' code, 200 ms before the stimulus and 1000 ms after
its onset. Halving the step gives 0.57 [0.50, 0.63] at 250 pA. The hit criterion of
the article and that of the authors' notebook (above 20 Hz, 400 ms after onset)
disagree on at most 2 of 200 trials at any intensity in the reference model.

## 7. Vigilance amplitude (2026-12-22)

The article gives no amplitude, so vigilance is a swept variable and is zero in the
reference curve. Detection rates at 400 pA:

| Vigilance (pA) | Rate |
| --- | --- |
| -5 | 0.06 [0.03, 0.10] |
| -2 | 0.44 [0.37, 0.51] |
| 0 | 0.71 [0.64, 0.76] |
| 1 | 0.82 [0.76, 0.87] |
| 2 | 0.88 [0.83, 0.92] |
| 5 | 0.98 [0.94, 0.99] |
| 10 | 1.00 [0.98, 1.00] |

No trial without a stimulus was a hit, from -5 to 10 pA.

## 8. The switch of model A, and where it comes from (2026-12-22)

Decisions 1 to 7 concern the shared cortex, which comes from Klatzmann et al. The
mesopontine switch belongs to model A alone and has another source: the reversible
switch of Phillips and Robinson (2007), as transcribed by Skeldon, Dijk and Derks
(2014), PLoS ONE 9(8):e103877, which is CC BY 4.0. Equations (5) and (6) and the
"PR" column of its Table 1 are used as published, with no fitting.

Reason for taking an existing switch rather than writing one: the behaviour model A
needs is a transition that is abrupt, reversible and shifted by a lesion, and this
model is the one in which those three are already characterised and quantified. Its
two saddle-node points, 1.45 and 2.46 mV, are reproduced here to four decimals
(`tests/test_switch.py`), which also checks that the transcription is faithful.

## 9. The sleep cycle is left out (2026-12-22)

Equation (7), the homeostatic and circadian drive, is not implemented. The drive to
the inhibitory population is an exogenous input instead.

Reason: that equation produces the twenty-four hour sleep cycle, which this project
does not model, and it is also how the source article proceeds when locating the
bifurcations. Leaving it out removes six parameters (chi, mu, nu_vh, nu_vc, omega,
alpha) rather than carrying them unused. The cost is that nothing here speaks to the
time of day, so no prediction may be made about circadian effects.

## 10. A lesion reduces one coupling strength (2026-12-22)

A lesion is implemented as a reduction of nu_mv, the projection from the inhibitory
to the monoaminergic population.

Reason: the system only ever sees the product nu_mv * q_max, so weakening the
projection and weakening the firing of its source give identical thresholds. This
was checked numerically and the difference is zero, not merely small
(`test_the_lesion_only_acts_through_the_product`). One factor therefore suffices, and
nu_mv is the one the lesion literature names. The consequence is that the model
cannot distinguish a lesion that removes neurons from one that silences them: any
prediction must be stated on the product.

## 11. Wake is the branch where the monoaminergic population dominates (2026-12-22)

A state counts as awake when the monoaminergic rate exceeds the inhibitory rate.

Reason, and a correction. A share of q_max would be wrong: the monoaminergic
potential cannot exceed its drive, 1.3 mV, which lies far below the firing threshold
of 10 mV, so its rate never approaches the maximum. At the drive it reaches 5.2 s^-1,
about five percent of q_max. Measured in the middle of the bistable range, at
D_v = 2 mV, the two branches are (Q_v, Q_m) = (0.35, 4.28) for wake and (5.82, 0.17)
for sleep. Comparing the two rates separates them by more than a factor of ten on
either branch and adds no free threshold. An earlier version of this module used half
of q_max and classified every state as asleep.

## How large a lesion the switch survives

Bistability holds until 94.5% of the projection is removed, located by bisection
over bounds wide enough to rule out thresholds escaping the search range. The upper
threshold meanwhile climbs steadily: 300% of its intact value at 80% lesioned, 389%
at 90%, 433% at 92.75%, and then the switch is gone.

This matters for model A because it separates two observations that must not be
confused: a lesion can raise the dose a long way while leaving the switch intact,
and only a near-total lesion abolishes it. Any prediction about a graded lesion
belongs to the first regime, and only a prediction about loss of consciousness
belongs to the second.

## 12. The marking is additive and selective (2026-12-22)

Model A acts on the cortex by adding a current to one of the two selective
populations. It is the same kind of current model B sends, and the same equation:
only its distribution differs.

Reason: the cortex of Klatzmann et al. takes an external current per population, an
additive term is the weakest assumption that gives the brainstem a say in which stream
ignites, and it is the form model B's current already takes, so a comparison of the two
models is a comparison of distributions and not of two different ways of acting on the
cortex.

A correction, since this entry first said something else. It claimed that the
alternative, a multiplicative gain on one stream, would additionally change the slope
of the detection curve and so mix selection with gain. That was an inference, and it is
wrong. Tested in `additif_contre_multiplicatif.py`: with the factor calibrated against
50 pA of additive marking, 1.125, the two detection curves agree to within 5 percentage
points over 200 to 350 pA, which is less than the binomial standard error of 6.5 points
at sixty trials. The two forms are indistinguishable by this measure.

The decision therefore rests on parsimony and on comparability, not on a measured
difference. Two consequences follow: the project cannot tell the two forms apart by a
detection curve, and no prediction may be made to rest on that distinction. What model
A cannot speak to either way is a change of gain: it addresses selection only.

## 13. The two models reach the same areas, with the same amplitude per population (2026-12-22)

`selection_current` takes its target areas from `vigilance_current`, so A and B act on
exactly the same areas by construction, and the amplitude is per population rather
than a budget to be shared.

Reason: a comparison has to isolate the one thing that differs. Equalising the total
current instead would hand the marked population twice what it receives under B, and
the difference measured would be one of dose. This was checked before any of this was
written: at equal totals, the marked population gains between 2.1 and 20.0 Hz, and the
difference survives at equal amplitude per population, so the effect is not a dose
effect. The preparation scripts hold the measurement.

## 14. No switch, no marking (2026-12-22)

`gated_by_switch` passes the marking only on trials whose brainstem sits on the wake
branch. On the sleep branch nothing is emitted.

Reason: this is the claim of model A that is worth testing, namely that the brainstem
does not merely raise or lower cortical excitability but decides whether there is any
selected content at all. The whole chain is tested end to end: at a dose inside the
bistable range the marked stream settles near 30 Hz while the other stays at zero; half
a millivolt past the fold the switch flips, the marking vanishes and both populations
sit at 0.03 Hz with no selectivity at all.

## 15. The usable amplitude, and why an ignition can be an artefact (2026-12-22)

Above a certain amplitude the marking ignites the cortex with no stimulus at all, and an
ignition that owes nothing to the stimulus is not a detection. Measured over 60 trials
with an ambiguous 250 pA stimulus, in `fenetre_amplitude.py`:

| Amplitude (pA) | A, no stimulus | A, with stimulus | B, no stimulus | B, with stimulus | B, first population wins |
| --- | --- | --- | --- | --- | --- |
| 40 | 0% | 5% | 0% | 0% | 43% |
| 50 | 0% | 47% | 0% | 2% | 45% |
| 55 | 0% | 88% | 0% | 13% | 42% |
| 60 | 0% | 92% | 0% | 35% | 43% |
| 70 | 100% | 100% | 0% | 52% | 48% |
| 85 | 100% | 100% | 0% | 50% | 48% |
| 100 | 100% | 100% | 77% | 93% | 55% |

Model A ignites unaided somewhere between 60 and 70 pA, model B somewhere between 85
and 100 pA. Concentrating the current on one population therefore lowers the threshold
for spontaneous ignition, which is consistent with the shared inhibition being less
recruited; the cortex alone needs 130 to 140 pA on both populations.

Two consequences. The tests use 60 pA, where neither model ignites by itself and A's
detection is robust across seeds, and they check the no-stimulus condition every time.
And the two models cannot be compared at one amplitude only: at 60 pA, A detects on 92%
of trials against 35% for B, which mixes selection with sensitivity. The comparison that
means something puts each model at its own operating point, A at 50 pA with 47% and B at
70 pA with 52%; there A selects the marked stream on every trial while B's winner is a
coin toss, 42 to 55% across the whole range.

## The noise trap, and the guard now in place

A measurement made earlier in the same session was wrong and had to be redone.
`Cortex.rest` builds its state for a single trial. Passing it a current already
repeated over trials broadcast the rates into the per-trial shape while the noise kept
the shape of one trial, so every trial then evolved identically: sixty trials were one
trial sixty times, probabilities came out as 0% or 100% by construction, and detection
appeared not to be monotone in amplitude. `rest` now raises on a per-trial current and
says to call `repeat` on the result, which is what gives each trial its own noise;
`test_rest_refuses_a_per_trial_current` and `test_repeat_gives_each_trial_its_own_noise`
hold the line. The repository itself was never affected, since `simulate` and the
figure script already called `rest` on one trial and repeated afterwards.

## Starting state matters inside the bistable range

A simulation that begins at rest lands on the sleep branch anywhere inside the
bistable range, because there the initial state decides the branch, not the drive. The
protocol therefore starts from the wake branch and then applies the dose, which is also
what an induction does. A first version of the end-to-end check started at rest and
reported an anaesthetised animal at every dose, including doses well below threshold.
Any future task that sweeps the dose has to carry the state forward in the same way.

## A fragility of the hierarchy fit, found while testing

On synthetic data, the order in which the draws are consumed changes the fit: over
the 120 possible orders, one failed to converge and one left the estimate outside the
tolerance, so the test failed about 1.7% of runs. The test now iterates over a sorted
sequence rather than a set, whose order depends on PYTHONHASHSEED, and the estimate is
identical to the last bit across hash seeds.

The real data are unaffected, since the builder reads them in file order, but the
optimiser is evidently close to its limits on some inputs. A failure to converge is
raised rather than silently returned, which is the behaviour to keep.

## Critical slowing down, and what it means for the task

Escape from the wake branch takes 1701 s at 0.0065 mV past the fold, 242 s at
0.137 mV and 34 s at 1.54 mV, against a membrane time constant of 10 s. This is the
expected signature of a saddle-node bifurcation, and it has two consequences.

For the code: a sweep has to hold each level long enough, and the error it makes
otherwise depends on the step as well as on the hold. Held for 1500 s with a step of
0.02 mV, a sweep lands on 2.48 mV going up and 1.44 mV coming down, which are exactly
the first levels past D_v^+ and below D_v^-; neither 6000 s per level nor a tenfold
finer integration step changes that. Held for only 300 s, the same sweep reports
2.52 mV, too high by 0.04 mV, and with a coarser step of 0.1 mV the error becomes a
whole level. Bistability is therefore tested directly in the suite, by showing that
the two states coexist at one drive, which costs seconds rather than minutes; the
sweep itself is kept as a preparation script.

For the predictions: close to the threshold the model takes minutes to switch, with
no change in the end state. Any prediction about the duration of induction has to
state the distance from the threshold, since the duration diverges there while the
outcome does not.

## Agreement with the article and with the authors' code

Implementation. With the parameters, spine rule and connectivity file of the authors'
code, its inhibitory threshold of 252.03 pA, and its update order (gating variables
and noise first, then currents, then rates), this implementation gives the same
noise-free E1 rates in all 40 areas, over 600 ms and for four intensities, within 1e-11
Hz. The comparison script is not distributed because it runs unlicensed code.

Reproduced from the article, with 400 trials per intensity and seed 1
(`scripts/figure_detection_curve.py`):

- V1 follows stimulus intensity and returns to baseline on hits and misses.
- Late activity in 9/46d is either high or near zero.
- The detection rate rises with intensity and a logistic curve is not rejected
  (deviance 12.4, 9 degrees of freedom, p = 0.19). Its upper asymptote is free.

Not reproduced:

- The detection rate levels off at 0.63. The article reports about 80% for its strong
  stimulus (Figure 2B), without giving its intensity in the legend. Decisions 3, 5
  and 7 each change this plateau by a comparable amount, so the cause cannot be
  identified from the published information.
- The article reports hit trials at approximately 40 Hz in the late frontoparietal
  network. Here hits settle near 30 Hz in 9/46d. Over 49 hits at 500 pA, 15 of the 40
  areas stay above 15 Hz, with a median of 29.4 Hz and a maximum of 44.1 Hz (OPRO).

Using pooled counts, a logit link and no SUB or PIR in `data/build_connectivity.py`,
which matches the connectivity file of the authors, leaves the plateau unchanged: no
rate moves by more than 0.01.
