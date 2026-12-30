# Modelling decisions

"The article" is Klatzmann et al. (2025), doi:10.1016/j.celrep.2025.115372. "The
authors' code" is `ulyssek/atoum` on GitHub, commit `8cff5b8`, which has no license
file (terms given later by email: see `data/README.md`):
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
written. At equal totals, 70 pA per population for B and 140 pA on one for A, the
marked population fires at 36.61 Hz under A against 11.65 Hz under B
(`scripts/preparation/divergence_a_b.py`). At equal amplitude per population it still
gains between 2.1 and 20.0 Hz over doses of 40 to 140 pA
(`scripts/preparation/divergence_controle.py`), so the effect is not a dose effect.
Corrected on 2026-12-30: this entry first gave the range of 2.1 to 20.0 Hz to the
comparison at equal totals; it is that of the comparison at equal amplitude.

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

## 16. The selector is reciprocal inhibition of inhibition (2026-12-26)

Model A needs a circuit that says which stream is selected. Three published
pieces are assembled, and the assembly is itself a decision to defend:
Humphries, Gurney and Prescott (2007) give the anatomy of the reticular
formation but select actions rather than stimuli, Mysore and Knudsen (2012) give
the computation, and equation 22 of Klatzmann et al. gives the transfer
function, which rule 1 requires to be the same in both models.

The implemented form is the minimal one: inhibitory units that inhibit one
another, with a single reciprocal strength `r`, and no recurrent excitation.
Mysore and Knudsen's full circuit has eight parameters whose values sit in a
supplementary table this project has not been able to open, so adopting it would
mean importing seven numbers we do not have.

`r` is the one free parameter of the selector, and it buys exactly one property:
the boundary follows the strength of the reference stream. With `r = 0` the
displacement ratio is exactly zero, the frozen boundary their paper reports as
the failure of a feedforward circuit, where they measure 0.03. The value 26.5 is
the smallest that meets both of their published targets at once, rounded up from
a measured 26.4438: a displacement ratio of at least 0.9, reached at 0.9564, and
a fall from 90% to 10% confined to a fifth of the range swept, reached at
0.1999. The range, 400 to 800 pA, and the reference, 500 pA, are conventions of
this project; their experiment is in degrees per second of looming speed, so the
number does not transfer as it stands.

## 16b. The divisive coefficient is not a free scale, and the budget is open

The initial plan expected the divisive coefficient `lambda` to be fixable
from Wong and Wang, which would have kept it out of the budget. That cannot be
done: their J_N,12 = 0.0264 nA multiplies a dimensionless synaptic variable in a
subtractive term, and a divisive term takes a dimensionless coefficient.

It was then tempting to call it a scale convention absorbed by `r`. **Measurement
says otherwise.** Holding the reference at 500 pA over a sweep from 400 to 800
pA, and asking for the two published targets at once:

| lambda | smallest r meeting both targets | fall, as a share of the range |
| --- | --- | --- |
| 0.25 | none up to 400 | 0.33 at best |
| 1.0 | 26.5 | 0.1999 |
| 4.0 | 35.1 | 0.1617 |

So `lambda` decides whether the circuit can be switch-like at all, and `r`
cannot compensate for it. It is a second quantity that constrains the selector.
It is fixed at 1 here, which lies inside the published range d_in in [0, 3] of
Mysore and Knudsen (2012) but is not a value read from their work, their own
coefficients being fitted within those bounds.

**Consequence for the parameter count, left open at this point.** Counting
`lambda` as free puts model A at four free parameters, beta, h_tag, r and
lambda, against two for model B, rather than the three against two the
initial plan projected. The honest way out is the one that plan already
proposed: give B the third parameter it wants anyway, a multiplicative factor on
the GABA_A conductance, rather than crippling A. What must not happen is
announcing an equality that the code does not hold. `predictions/parameter-budget.md`
is to carry the real figure, and the test proposed there should count what the
code marks as free rather than what this file claims.

## 17. The selector is graded, not a winner-take-all (2026-12-26)

Mysore and Knudsen are explicit that switch-like responses in the optic tectum
do not drive the loser to zero: its response keeps scaling with its own absolute
strength. The marking therefore accepts graded weights, `marking_current`, and
the hard winner-take-all `selection_current` is kept only as its limit, because
the sensitivity analysis of decision 15 was run with it.

**This bounds what the comparison between A and B can show, and corrects the
conclusion of the earlier divergence test.** That test imposed a winner from
outside the model. With the selector in place, two exactly equivalent streams
split the marking evenly, so A's current is flat across populations, which is the
shape of B's. Checked numerically: A with weights 0.5 and amplitude 2*beta
equals B at beta, to a maximum difference of 0.0 over all 40 areas. Since beta is
a free parameter of both models, nothing measurable separates them at a perfectly
ambiguous stimulus. The winning population receives from 50% of beta, at equal
strengths, to 99% at a 200 pA difference.

A discriminating test therefore needs streams of *unequal* strength, and the
observable is not "A separates the streams and B does not" but "the asymmetry of
the marking follows the imbalance between the streams in a way a common drive
cannot produce". `predictions/test-1-*.md` has to be written on that basis.

## 18. The brainstem reads the cortical current, and reads it at its strongest

The selector needs a strength per stream. It reads the excitatory current of the
cortex, equation 16, in pA, which is the unit equation 22 takes, so there is no
conversion and no parameter: reading rates would have cost a gain and an offset,
both free. It reads over the areas below the hierarchy threshold the marking
already uses, so the brainstem reads low and marks high, and the two masks
partition the forty areas exactly, ten against thirty.

**The readout is the maximum over those areas, and that was decided after seeing
a measurement.** The first version took their mean. Measured that way model A has
nothing left to do, for a reason that is worth stating on its own: the two
selective populations of each area share an inhibitory population, and that is
enough for the cortex to resolve the competition by itself. At 140 pA carried on
both streams with a 1 pA difference, the cortical current comes out with a 357 pA
difference. Below 140 pA the averaged current stays under the 400 pA threshold of
equation 22 and the selector is mute. Both change at the same stimulus, because
it is the same cortical transition, so averaging leaves no regime in which the
brainstem decides anything the cortex has not already decided.

The maximum opens that regime, and the justification for it predates the
measurement: in the circuit the selector is taken from, each tectal neuron
answers for its own receptive field, not for a mean over the cortex, so a
stream's strength is that of its strongest representation. Averaging dilutes a
localised stimulus among areas that carry none, which is what was seen, V1 at
858 pA coming out as 445 pA over ten areas. Both readouts stay available, because
the comparison between them is itself a result.

## 19. Where model A says something model B cannot (2026-12-27)

With the maximum readout there is a window, and it is narrow. The selector
becomes active from 120 pA, where the cortex does not resolve anything until
140 pA. Between the two the brainstem decides first. Measured at 130 pA on both
streams with a 1 pA difference: the two populations stay 18 pA apart, so the
cortex has resolved nothing, and the marking nonetheless comes out with 33.6 pA
of asymmetry, against 0.000 for model B, computed rather than assumed. At 135 pA,
25.6 pA; at 120 pA, 55.3 pA. Above 140 pA the asymmetry saturates at 60 pA, but
there the cortex has already chosen and the brainstem only copies it.

So the discriminating observable is **the amplification of a small asymmetry near
the perceptual threshold**, not selectivity under a frankly ambiguous stimulus,
which distinguishes nothing. `predictions/test-1-*.md` is to be written on that
window, with the intensity range stated.

This is also the sharpest statement of what could falsify model A: if a measured
brainstem signal carries no content information in that window, A is wrong there,
and outside the window no measurement can tell the two models apart.

## 20. Closed loop, noise, and what survives of the window (2026-12-27)

Decision 19 was measured without noise and with the loop open. Both limits are
now lifted. `brainstem/loop.py` recomputes the marking from the cortical current
at every integration step, with one rule that adds no parameter: nothing is sent
on a trial whose strongest stream is below the rheobase of equation 22, b / a,
since the selector's weights are normalised and would otherwise send the full
marking to a cortex at rest.

One hundred trials per cell, seed 20261227, the same noise draw for the three
conditions, a sustained stimulus on V1 carried by both streams with a small
supplement on the second, read in area 9/46d over the last 300 ms. Share of
trials in which the stronger stream ends above the other, with 95% Wilson
intervals:

| Both streams | Supplement | Cortex alone | Model B | Model A |
| --- | --- | --- | --- | --- |
| 120 pA | 1 pA | 0.61 [0.51, 0.70] | 0.61 [0.51, 0.70] | 1.00 [0.96, 1.00] |
| 130 pA | 1 pA | 0.81 [0.72, 0.88] | 0.79 [0.70, 0.86] | 1.00 [0.96, 1.00] |
| 135 pA | 1 pA | 0.95 [0.89, 0.98] | 0.90 [0.83, 0.95] | 1.00 [0.96, 1.00] |
| 120 pA | 5 pA | 0.91 | 0.88 [0.80, 0.93] | 1.00 [0.96, 1.00] |

With no supplement the three sit at chance, 0.51 to 0.56. From a 5 pA supplement
at 130 pA upwards, and at 20 pA everywhere, all three are at 1.00. So the window
survives the noise, and it is where decision 19 put it: a small asymmetry near
threshold. Model B is indistinguishable from the cortex alone throughout, which
is what a stream-blind drive should give.

**Two limits on this result, to be carried into the predictions.** First, what
model A changes is *which* stream dominates, far more than *whether* the cortex
ignites: at 130 pA with 1 pA the share of trials above the 15 Hz detection
threshold is 0.07, 0.06 and 0.09 for the three conditions, and at 120 pA it is
zero for all, the dominance being read on rates below 0.2 Hz. A test on
detection rates would therefore miss the difference; a test on the decoded
content of sub-threshold activity would not. Second, at 135 pA the intervals of
A and B almost touch, so the usable window is closer to 120 to 130 pA. The
intervals describe one seed and one amplitude, 60 pA, and nothing here was
corrected for the twelve cells looked at.

## 21. Model B's third parameter (2026-12-27)

`vigilance_gaba` scales the two GABA_A conductances of the cortex by one factor.
It is stream-blind, so it stays inside the definition of B, and a factor of one
returns the shared cortex unchanged. It brings B to three free parameters against
five for A; no value has been fitted, and none of the comparisons above use it.

## 22. The window holds across seeds and amplitudes (2026-12-27)

Decision 20 rested on one seed and one amplitude. Repeated on five seeds of 100
trials at 60 pA, and on one seed at 30 and at 45 pA. Share of trials in which
the stronger stream dominates, mean of the five seeds, with the range in
brackets:

| Both streams | Supplement | Cortex alone | Model B | Model A |
| --- | --- | --- | --- | --- |
| 120 pA | 1 pA | 0.556 [0.50, 0.61] | 0.580 [0.54, 0.61] | 1.000 [1.00, 1.00] |
| 130 pA | 1 pA | 0.796 [0.70, 0.85] | 0.768 [0.69, 0.83] | 1.000 [1.00, 1.00] |
| 135 pA | 1 pA | 0.924 [0.88, 0.95] | 0.888 [0.87, 0.90] | 0.996 [0.98, 1.00] |

At 30 and 45 pA model A gives 1.00 in the three cells. Ignition barely moves:
at 130 pA + 1 pA, 0.068, 0.048 and 0.082 of trials for the three conditions.
One caution on reading this: under A the dominance is read in a marked area at
rates below 1 Hz, so it partly reflects the marking itself. It is what the model
claims, not an independent confirmation.

## 23. Pain reaches the selector directly (2026-12-27)

`model_a_current` takes a `direct` current added to the strength the brainstem
reads and never to the cortex. A stream can then be selected and marked while
the sensory cortex carries nothing for it; below the rheobase once added to the
resting current, nothing is sent. Model B has no counterpart, which makes this
the one place where the models differ by their input graph. Its amplitude is a
free parameter that only test 5 uses, and it is not counted in the budget until
that test is written.

## 24. What the GABA_A factor does, and the two derived orders (2026-12-27)

Measured without noise: ignition at 150 and 250 pA survives a factor of 1.1 and
is gone at 1.2, while the resting rate in area 9/46d falls monotonically from
0.046 Hz at 0.8 to 0.007 Hz at 1.5. Under model B a lesion of the brainstem
lowers the factor needed to abolish ignition, from 1.465 intact to 1.148 with
the vigilance current removed, 78.4%; model A's switch predicts the opposite
sign. And in closed loop the detected-versus-missed separation appears in the
selector 40 to 90 ms before area 9/46d over four seeds, and 10 to 30 ms before
V1, a lead too close to the 5 ms sampling to rely on. Both are written up as
drafts in `predictions/`.

## 25. The two visual tasks are not interchangeable for test 1 (2026-12-27)

Read in the method sections, with no dataset opened. The IBL task shows one
stimulus per trial, left or right, at 100, 25, 12.5, 6.25 or 0% contrast. The
task of Steinmetz et al. 2019 shows stimuli on either side, on both or on
neither, and rewards the higher contrast. Only the second has two competing
streams, so the two-stream form of test 1 can only be run on Steinmetz; IBL
serves test 2 and a single-stimulus form of test 1.

Each side of the Steinmetz task takes 0, 25, 50 or 100% contrast (axes of its
Figure 1c and pedestals of its Extended Data Figure 1), so two competing stimuli
differ by 25 points at least.

The model's detection curve for a single stream, cortex alone, five seeds of 100
trials (20261227 and 1 to 4):

| Current | Ignited trials, mean of 5 seeds | Range |
| --- | --- | --- |
| 110 pA | 0.000 | 0.00 to 0.00 |
| 115 pA | 0.022 | 0.00 to 0.05 |
| 118 pA | 0.116 | 0.10 to 0.13 |
| 122 pA | 0.466 | 0.43 to 0.49 |
| 125 pA | 0.782 | 0.76 to 0.82 |
| 128 pA | 0.940 | 0.92 to 0.97 |
| 130 pA | 0.982 | 0.95 to 1.00 |

A second stream of equal strength removes
almost all of it: 0.016 of trials ignite at 130 pA on both streams (decision 22).
No contrast-to-current map is chosen here. It needs an offset and a gain, and how
to fit them is settled in decision 26.

One tension is recorded now rather than after the data: mice turn the wrong way
on 20.0% of trials with competing stimuli of similar contrast, the cortex alone
lets the weaker stream dominate on 20.4% of trials at 130 pA + 1 pA, and model A
on none.

## 26. An affine contrast-to-current map, fitted on Steinmetz (2026-12-27)

The map chosen: contrast c on a side gives base + gain x c on that stream,
fitted on the misses published by Steinmetz et al. 2019 and on nothing else.
Three assumptions are made to do it. The 10.1% of misses on a single
high-contrast stimulus are disengagement, which the model does not have. High
means 100% and low means 25%. A miss is a trial in which neither stream ignites.
The 29.8% of misses on a single low-contrast stimulus then ask for 0.781 of
detected trials at (25%, 0%).

Two published points do not fix three unknowns, so the base stays free and the
gain follows from it. Cortex alone, one seed, 100 trials per point:

| Base | Gain | 25 points of contrast | Detected trials at zero contrast |
| --- | --- | --- | --- |
| 0 pA | 5.011 pA per point | 125.3 pA | 0.00 |
| 115 pA | 0.569 | 14.2 pA | 0.00 |
| 125 pA | 0.294 | 7.3 pA | 0.00 |
| 130 pA | 0.194 | 4.9 pA | 0.01 |
| 135 pA | 0.114 | 2.8 pA | 0.12 |
| 140 pA | 0.053 | 1.3 pA | 0.51 |

The false-alarm rate of the mice would fix the base. It is not given as a
number in the text of the article, and its Extended Data Figure 1, at the 800 by
1078 pixels served by the open-access copy, carries no axis ticks on the panels
concerned, so it was not read off the figure.

What the map shows, for bases 0, 125, 130 and 135 pA and the pairs 0/25, 25/50
and 50/100: the stronger stream dominates on 1.00 of trials for the cortex
alone, for model B and for model A, in all twelve cases. Repeated on two more
seeds for each of the four bases, the lowest value over the three seeds is 0.99,
for model B at 0/25 with bases of 0, 125 and 135 pA. Two things follow.

1. On the unequal pairs of this task the two models make the same prediction
   about which stream dominates. The window of decision 22 is not sampled by a
   25-point step under any of these maps.
2. The third published figure, 20.0% of wrong turns for stimuli of similar
   contrast, is reproduced by none of the three: all give 0%. The model, with or
   without a brainstem, is more accurate than the animals.

The models still differ on equal contrasts, in how often the cortex ignites and
not in which stream wins: at 50/50 with a base of 130 pA, 0.50 of trials for the
cortex alone, 0.41 for B and 0.63 for A; over three seeds, 0.39 to 0.50, 0.37
to 0.41 and 0.52 to 0.63. The order B, cortex, A holds on every seed for the
bases of 130 and 135 pA at 25/25 and 50/50, but the size moves with the base, so
it is a lead and not a prediction.

## 27. Test 1 takes the single-stimulus form (2026-12-27)

Chosen after decision 26 showed that the two-stream form does not
separate the models on the published tasks. The choice follows simulations and
precedes any data. In closed loop, over three seeds of 100 trials, the selector
of model A carries the side of a single stimulus on 1.00 of trials, detected or
missed, from 118 to 250 pA, and the marking it sends back grows from 34 to 60
pA. Model B carries no side by construction.

The form is weaker than the one it replaces. In the model the side is carried
by V1 and by area 9/46d on every trial as well, so a positive result shows that
the brainstem signal is not a common level, not that the brainstem selects.
Visual structures of the midbrain are excluded from the test for that reason.

## 28. What tests 4 to 7 show before any data (2026-12-27)

Derived by simulation and written as drafts in `predictions/`. Four findings,
none of which was expected when the tests were first formulated.

1. The anaesthetic of model A does not silence the cortex. Turning the switch
   off removes the marking and nothing else: 0.82 of trials ignite with the
   marking and 0.79 without at 125 pA, 1.00 and 1.00 at 250 pA. Model A keeps
   the asymmetry of the transition, off at 2.46 mV and on again at 1.45 mV, but
   not the loss of the response.
2. Model B loses the response and has no asymmetry: ignition at 250 pA is lost
   and recovered at the same GABA_A factor, 1.45, within one step of 0.05.
3. Model A gives no late, widespread response to a 20 ms cortical pulse, awake
   or not. Model B gives one on 0.10 to 0.20 of trials after a pulse in V1 and
   on none after a pulse in F1, over three seeds. The calibration of test 6
   fails for A and holds only in outline for B.
4. The first formulation of test 4 is contradicted. Model A predicts no ordering
   from simple to executive functions, and in both models the dorsolateral
   prefrontal areas are not the last to respond; the areas that return last in
   B (2, F1, STPc, 25) are those that depend on the marking in A. The test does
   not separate the models.

Test 5 behaves as intended: a direct input raises the selector rate from 1.7 to
49.9 Hz between 100 and 500 pA with no ignited trial, while the same input
through the cortex under model B ignites every trial from 150 pA.

Coverage of the brainstem, read in the articles and their supplements, not in
the data. The IBL article names the pedunculopontine nucleus, the parabrachial
nucleus, the laterodorsal tegmental nucleus, the cuneiform nucleus and the
rostral and caudal pontine reticular nuclei among the regions of its analyses,
which require at least two sessions and twenty well-isolated neurons; neuron
counts per region are not printed. Steinmetz et al. 2019 record the midbrain
reticular nucleus (857 neurons), the periaqueductal grey (130) and the deep
superior colliculus (997), and no pontine region.

## 29. Model A is kept as specified; a variant is declared beside it (2026-12-27)

Decision 28 left a choice: let the anaesthetic of model A act on the cortex as
well, or keep the model and report that it fails the two calibration tests. The
most defensible course is taken. It is this.

Model A is not changed. It was specified before these simulations, and editing
it after seeing it fail would turn a prediction into a fit. Its failure on tests
6 and 7 is a result and is reported as one.

A variant, A-prime, is declared next to it and labelled post hoc everywhere it
appears. On the sleep branch of the switch the GABA_A conductances of the cortex
are scaled by one factor (`cortex_under_switch`). Three reasons for this form
and no other. The anaesthetic still acts on the switch alone, which is the claim
of Devor and Baron; the cortical change is a consequence of the switch, not a
second site of drug action, so the variant does not become model B. It reuses
the operation model B already has, so no new mechanism enters. And it costs one
parameter, counted apart: A-prime carries six against three, and the comparison
of record stays A against B.

The alternative considered was to let the drug act on the cortex directly in
model A, as it does in B. It was rejected because the loss of the response
would then come from the cortex and the switch would add nothing but a delay.

What the variant does, with the dose ramped on the switch in steps of 0.1 mV
and both states carried over, 20 trials, three seeds:

| Factor on the sleep branch | Stimulus | Response lost at | Response back at |
| --- | --- | --- | --- |
| 1.0, model A as specified | 125 and 250 pA | never | never lost |
| 1.2 | 125 and 250 pA | 2.6 mV | 1.4 mV |
| 1.5 | 125 and 250 pA | 2.6 mV | 1.4 mV |

The three seeds give the same doses in every row. The variant has both the loss
and the asymmetry, and the asymmetry is the one of the switch, 2.46 against
1.45 mV. It does not repair test 6: the awake response to a brief pulse is that
of model A and has no late component.

## 30. Three open points of decision 29, closed by simulation (2026-12-27)

Decision 29 left three things unverified. Each was simulated on three seeds,
after the variant was declared and before any data.

**The factor of the variant has a floor and no preferred value.** Same protocol
as decision 29, factors below 1.2:

| Factor on the sleep branch | Response to 125 pA | Response to 250 pA |
| --- | --- | --- |
| 1.05, 1.1, 1.15 | lost at 2.6 mV, back at 1.4 mV | never lost |
| 1.2, 1.5, 2.0, 3.0 | lost at 2.6 mV, back at 1.4 mV | lost at 2.6 mV, back at 1.4 mV |

The doses of loss and return are those of the switch for every factor tried, so
no prediction of the variant on tests 3, 4 and 7 depends on the value. The
variant needs a factor of 1.2 or more to lose the response to a strong stimulus;
the floor lies between 1.15 and 1.2. The factor is therefore not tuned: any
value from 1.2 up, tried as far as 3.0, gives the same result. It stays a
counted parameter because the data of test 7 do not identify it.

**The variant on the other tests.** Awake, it is model A to the bit: the same
parameter object, and the same trajectory under the same seed in closed loop
(maximum difference 0 Hz). Tests 1, 2 and 5 and the awake part of test 6 are
therefore those of A. Test 3: the response is lost at 2.6, 4.1 and 7.4 mV for a
lesion of 0, 40 and 80%, which are the doses at which the switch of model A
turns off on a grid of 0.1 mV. Test 4: when the switch turns back on, 18 to 25
areas recover within 20 ms and the latency does not follow the hierarchy
(Spearman rho from -0.24 to 0.12, p of 0.34 or more, n = 18 to 25); the variant
predicts a return in one block. Test 6 on the sleep branch: no ignited trial
after a 20 ms pulse.

**Why model A fails test 6.** The cause is the duration of the pulse. Awake,
with a pulse of 500 pA on V1, model A ignites in no trial after 20 or 50 ms, in
0.00 to 0.04 of trials after 100 ms, 0.52 to 0.68 after 200 ms and 0.98 to 1.00
after 500 ms. Model B ignites in 0.04 to 0.08 of trials after 20 ms and 0.82 to
0.90 after 200 ms. The selector engages on every pulse (marking of 55 to 60 pA)
but the marking comes after a short pulse has ended, whereas the vigilance of B
is already there. Model A is not changed for this. The failure stays reported,
now with its cause, and it yields a prediction of A: no late response to a
stimulation shorter than about 100 ms.

Scripts: `test7_variante.py`, `variante_autres_tests.py`, `test6_duree.py`.

## 31. How a result is read: the decision rules (2026-12-28)

The drafts of tests 1 to 3 said "for A", "for B" or "inconclusive" without a
number. This decision fixes the rule, before any data is opened. It is coded in
`src/selector_or_gain/analysis/verdict.py`, so that the rule that is frozen is
the rule that will run.

**Three outcomes, fixed in advance.** The protocol of the adversarial
collaboration on consciousness states for each theory which outcomes support,
refute or challenge it before the data exist (Melloni et al. 2021; Melloni et
al. 2023). The same is done here, per test, with no pooled score.

**A model that predicts no effect cannot be supported by a non-significant
test** (Altman and Bland 1995). Model B predicts no side information in the
brainstem (test 1) and no separation of detected from missed trials there (test
2). Absence is therefore shown the way equivalence is shown: by rejecting every
effect at least as large as a stated bound (Schuirmann 1987; Lakens 2017).

**The bound comes from a positive control, not from the models.** The models
give currents in pA and rates of model populations; they do not give the size
of a decoding score in recorded units, so no bound can honestly be derived from
them. The bound is a share of the same score measured in the same animals in a
region where the effect is established: primary visual cortex for the side of
the stimulus (test 1), secondary motor cortex for detection (test 2). The
contrast "effect minus share of control" is tested directly, as in three-arm
non-inferiority trials (Pigeot et al. 2003). The share is one half: the FDA
guidance on non-inferiority trials (2016, p. 28) states that "Choosing M2 as 50%
of M1 has become usual practice" for cardiovascular outcome studies. It is a
convention, taken from another field, and is declared as such: the verdict of
record uses 0.5, and the verdicts at 0.25 and 0.75 are reported beside it.

**No verdict without assay sensitivity.** If the positive control is not itself
above zero, the recordings could not have shown the effect, and the test is
inconclusive whatever the tested region shows (FDA 2016, p. 2).

**The verdicts.** One two-sided interval per quantity.

| Effect in the tested region | Effect minus half of the control | Verdict |
| --- | --- | --- |
| interval above zero | interval not below zero | for A |
| interval not above zero | interval below zero | for B |
| interval above zero | interval below zero | inconclusive: present but weak |
| anything else, or control not above zero | | inconclusive |

Where the two models predict opposite signs (test 3, and the latency difference
of test 2), the rule is the three-way directional one of Jones and Tukey (2000):
interval above zero, below zero, or containing zero.

**The score.** For decoding, the balanced accuracy of a cross-validated
regularised logistic regression minus the mean of its null distribution: the
estimator of the IBL brain-wide map (International Brain Laboratory 2025). Its
window, 0 to 100 ms after stimulus onset, is not kept: the same article gives
latencies of about 100 to 120 ms for visual encoding in the midbrain and
pontine reticular nuclei, so that window would end before the signal under
test. The window is 0 to 200 ms, the span in which model A states that the
side is carried (test 1), on trials with no movement in it. That choice uses a
published latency and is declared as such. The null comes
from pseudo-sessions where the generative process of the task is known, because
shuffling trials gives false positives on drifting signals (Harris 2020, a
preprint that has not been peer reviewed); elsewhere, from permutation of the
labels within contrast level.

**The unit is the animal.** Sessions are nested in animals and are not
independent (Aarts et al. 2014). Sessions are averaged within each animal and
the interval is a Student interval on the animal means; only animals in which
both regions were recorded enter the presence rule. A hierarchical bootstrap
over animals and sessions (Saravanan et al. 2020) was coded first and rejected
on its measured error rate. Synthetic scores with a known truth, two sessions
per animal, noise of half the control effect, 2000 data sets, nominal rate
0.0083 per side:

| Animals | Bootstrap, "for A" when B is true | Bootstrap, "for B" at the bound |
| --- | --- | --- |
| 5 | 0.0330 | 0.0290 |
| 10 | 0.0205 | 0.0125 |
| 20 | 0.0110 | 0.0070 |
| 40 | 0.0050 | 0.0015 |

Steinmetz et al. (2019) recorded 10 mice. The bootstrap would have run at more
than twice its stated rate there.

**Multiplicity.** Three tests return a verdict. The family-wise rate is 0.05,
split by Bonferroni: every interval is two-sided at 1 - 0.05/3, that is 98.33%.
(Superseded on the level of the intervals by decision 32: 98.75%.)

**Measured error rates of the rule retained.** 10 000 synthetic data sets per
condition, 3 to 40 animals, noise of 0.5, 1 and 2 times the control effect,
animal effects independent or half shared between the two regions (script
`regle_decision_taux.py`). With normal scores the worst rates over all
conditions are 0.0097 for a wrong "for A" and 0.0095 for a wrong "for B",
against a nominal 0.0083 and a Monte Carlo standard error of 0.0009. With
strongly skewed scores (centred exponential) a wrong "for A" stays at 0.0033 or
less and a wrong "for B" reaches 0.0179. Three tests at that rate would give a
family-wise rate of 0.054 instead of 0.05. The assumption of near-normal animal
means therefore matters for the verdict "for B" and is to be checked on the
positive control before the tested region is looked at.

Share of correct verdicts, normal scores, independent animal effects:

| Noise | Animals | "for A" when the effect equals the control | "for B" when the effect is zero |
| --- | --- | --- | --- |
| 0.5 | 5 | 0.25 | 0.07 |
| 0.5 | 10 | 0.94 | 0.32 |
| 0.5 | 20 | 1.00 | 0.73 |
| 0.5 | 40 | 1.00 | 0.98 |
| 1.0 | 10 | 0.17 | 0.05 |
| 1.0 | 20 | 0.70 | 0.18 |
| 1.0 | 40 | 0.99 | 0.43 |

A verdict for B is much harder to reach than a verdict for A. With 10 animals
the rule will most often return "inconclusive" if B is true. That is the price
of not reading absence into a wide interval, and it is stated here so that an
inconclusive result is not mistaken for a failure of the analysis.

**What is already known from the published articles.** The data are not new, so
what the articles already report is declared (Weston et al. 2019; van den Akker
et al. 2021). The IBL brain-wide map reports decoding of the stimulus side in
the midbrain reticular nucleus and in the motor layers of the superior
colliculus, and later visual encoding in those two regions and in the rostral
pontine reticular nucleus. Steinmetz et al. (2019) report choice-selective
neurons in the midbrain reticular nucleus, neurons that encode the visual
stimulus "occasionally" in several midbrain nuclei including that one, and
visual responses on missed trials. That some visual signal reaches the midbrain
tegmentum is therefore already published, and test 1 is not blind on it. The
part on detected trials is demoted to a replication. The confirmatory outcome
of test 1 is the side decoded on missed trials at no movement, against the
bound set by the positive control: a score of that kind was not found in the
text of either article. Missed trials exist only in Steinmetz et al. (stimulus
present, wheel not turned); in the IBL task the mouse must turn the wheel within
60 s.

**The base of the contrast-to-current map is a nuisance parameter.** Decision 26
left it free. It is not chosen: every prediction that uses the map is given for
each of the bases 0, 125, 130 and 135 pA, as a multiverse (Steegen et al. 2016).
On the unequal pairs of the task the stream that dominates is the same for all
four (decision 26); at equal contrasts the share of ignited trials moves with
the base, which is why that difference stays a lead and returns no verdict. No
verdict of tests 1 to 3 depends on the base: test 1 takes the single-stimulus
form (decision 27). If a single value is needed later, it is set from the
false-alarm rate of the behaviour, which does not involve the neural outcome
and so cannot select for it (Kriegeskorte et al. 2009).

**Alternatives considered.** A Bayes factor between the two models (Lakens et
al. 2020) needs each model to give a distribution of the measured score; they
do not, so the prior on the effect under A would be invented. A bound set at
the effect the study has 33% power to detect (Simonsohn 2015) was designed to
evaluate a replication against an original study, and there is none here.

**Limits.** The share of one half is a convention. The rule assumes animal
means close to normal. Test 3 rests on published group data that are not yet in
hand, so its rule is fixed only in form: the sign of the dose ratio between
lesioned and intact animals, read with the directional rule.

Sources, each checked against its record in PubMed, Crossref, bioRxiv or the
document itself:

- Aarts E, Verhage M, Veenvliet JV, Dolan CV, van der Sluis S. Nat Neurosci
  2014;17(4):491-6. doi:10.1038/nn.3648
- Altman DG, Bland JM. BMJ 1995;311(7003):485. doi:10.1136/bmj.311.7003.485
- Food and Drug Administration. Non-Inferiority Clinical Trials to Establish
  Effectiveness: Guidance for Industry. November 2016.
- Harris KD. Nonsense correlations in neuroscience. bioRxiv 2020.
  doi:10.1101/2020.11.29.402719
- International Brain Laboratory. Nature 2025;645:177.
  doi:10.1038/s41586-025-09235-0
- Jones LV, Tukey JW. Psychol Methods 2000;5(4):411-4.
  doi:10.1037/1082-989x.5.4.411
- Kriegeskorte N, Simmons WK, Bellgowan PSF, Baker CI. Nat Neurosci
  2009;12(5):535-40. doi:10.1038/nn.2303
- Lakens D. Soc Psychol Personal Sci 2017;8(4):355-362.
  doi:10.1177/1948550617697177
- Lakens D, McLatchie N, Isager PM, Scheel AM, Dienes Z. J Gerontol B Psychol
  Sci Soc Sci 2020;75(1):45-57. doi:10.1093/geronb/gby065
- Melloni L, Mudrik L, Pitts M, Koch C. Science 2021;372(6545):911-912.
  doi:10.1126/science.abj3259
- Melloni L, Mudrik L, Pitts M, et al. PLoS One 2023;18(2):e0268577.
  doi:10.1371/journal.pone.0268577
- Pigeot I, Schäfer J, Röhmel J, Hauschke D. Stat Med 2003;22(6):883-99.
  doi:10.1002/sim.1450
- Saravanan V, Berman GJ, Sober SJ. Neurons Behav Data Anal Theory 2020;3(5).
- Schuirmann DJ. J Pharmacokinet Biopharm 1987;15(6):657-80.
  doi:10.1007/BF01068419
- Simonsohn U. Psychol Sci 2015;26(5):559-69. doi:10.1177/0956797614567341
- Steegen S, Tuerlinckx F, Gelman A, Vanpaemel W. Perspect Psychol Sci
  2016;11(5):702-712. doi:10.1177/1745691616658637
- Steinmetz NA, Zatka-Haas P, Carandini M, Harris KD. Nature 2019;576:266-273.
  doi:10.1038/s41586-019-1787-x
- Van den Akker OR, Weston S, Campbell L, Chopik B, et al. Meta-Psychology
  2021;5. doi:10.15626/mp.2020.2625
- Weston SJ, Ritchie SJ, Rohrer JM, Przybylski AK. Adv Methods Pract Psychol
  Sci 2019;2(3):214-227. doi:10.1177/2515245919848684

## 32. Three open points of decision 31, closed (2026-12-28)

**The level of the intervals is raised to 98.75%.** Decision 31 found that with
strongly skewed scores a wrong "for B" reached 0.0179, above the share of one
test, 0.0167. Two other intervals were tried on the same synthetic data and do
no better: the modified t interval of Johnson (1978), coded from memory of its
formula and not checked against the article, gives 0.0176; a studentised
bootstrap gives 0.0515 with three animals (script `regle_intervalles.py`,
criterion written in the script before its output was read). The Student
interval is kept and its level is set by simulation instead, at the first of
three values tried that keeps the worst rate under 0.0167 in every condition,
skewed scores included (20 000 data sets per condition, 3 to 40 animals, script
`regle_niveau_part.py`):

| Share | Level of the intervals | Worst wrong "for A" | Worst wrong "for B" | Within 0.0167 |
| --- | --- | --- | --- | --- |
| 0.5 | 98.33% | 0.0040 | 0.0184 | no |
| 0.5 | 98.75% | 0.0029 | 0.0146 | yes |
| 0.5 | 99% | 0.0022 | 0.0123 | yes |

With normal scores the worst rate at 98.75% is 0.0079. The family-wise rate of
0.05 therefore holds for scores as skewed as a centred exponential, which is
more skewed than a mean of cross-validated accuracies is expected to be. The
cost with 10 animals and noise of half the control: a correct "for A" falls
from 0.94 to 0.92, a correct "for B" from 0.32 to 0.28. The code and the drafts
now say 98.75%; the 98.33% of decision 31 is superseded.

**The share of one half is more than a convention.** The same simulation, at
98.75%:

| Share | Worst wrong "for B", skewed scores | Correct "for B", 10 animals | Correct "for B", 20 animals |
| --- | --- | --- | --- |
| 0.25 | 0.0250 | 0.07 | 0.19 |
| 0.5 | 0.0146 | 0.28 | 0.69 |
| 0.75 | 0.0075 | 0.52 | 0.93 |

A share of 0.25 cannot be tested within the error budget and almost never
returns a verdict at these sample sizes. A share of 0.75 is well controlled but
calls absent an effect three quarters the size of the one in visual cortex,
which model B does not predict. One half is the smallest of the three whose
error rate holds. It stays the share of record; the verdicts at 0.25 and 0.75
are reported beside it, with the note that the first is not error-controlled.
No other value was chosen.

**The animals of test 1 are enough for a verdict to be possible.** Extended Data
Table 1 of Steinmetz et al. (2019) gives the number of mice per region, out of
10: midbrain reticular nucleus 7, primary visual area 8, secondary motor area
9. At least 7 + 8 - 10 = 5 mice therefore have both regions of test 1, and at
least 6 both regions of test 2, above the minimum of three; the exact numbers
need the session list. They are few: at 98.75%, with noise of half the control,
5 animals give a correct "for A" in 0.18 of cases and 7 animals in 0.57; a
correct "for B" in 0.05 and 0.13. Test 1 on this data set can support A and is
unlikely to support B. This is stated before the data are opened.

Source added: Johnson NJ. J Am Stat Assoc 1978;73(363):536-544.
doi:10.1080/01621459.1978.10480051 (record checked on Crossref; article not
read).

## 33. What is frozen when the data cannot be opened first (2026-12-28)

Two items stood between the drafts and their freezing: the list of sessions of
test 1, and the article of Minert and Devor for test 3. Neither can be had
before the freeze. The first needs the data, which may not be opened before the
predictions are committed. The second is behind a paywall.

**Rules are frozen, not lists.** For an analysis of existing data, what can be
fixed in advance is the rule that selects the observations, with the selection
then reported in full (Weston et al. 2019; Van den Akker et al. 2021). The
inclusion rules of test 1 are written in its prediction file. Every threshold in
them is the one the source article applies to its own analyses, so that none is
chosen here: a session with at least 12 trials of each type, a region with at
least 13 units, a trial without movement from -50 to 400 ms, and missed trials
dropped after two consecutive misses, from Steinmetz et al. (2019); sessions of
at least 400 trials, first movement between 0.08 and 2 s, and regions of at
least 5 well-isolated neurons per session and 20 in all, from the International
Brain Laboratory (2025). The decoder is that of the latter article: logistic
regression with an L1 penalty, balanced classes, nested five-fold
cross-validation, ten runs. Two rules are chosen here: only trials with a
stimulus on one side, and a floor of 5 missed trials on each side, one per
fold. The first rule written asked for 12 on each side. The figures printed in
the article (9,538 trials over 39 sessions; 10.1% and 29.8% of missed trials at
high and low contrast) put it at 1 to 3 of the 11 recordings of the midbrain
reticular nucleus at most, against 6 to 9 for 12 in all with 5 on each side.
The rule was changed on 2026-12-29 on those figures, before any data, and the
verdict under the first rule is reported beside the verdict of record.

**The rule of test 3 is written for every shape the published data can take**:
paired animals, two groups with a spread, values read from a figure, or no
spread at all, which is inconclusive. The interval for two groups does not
assume equal variances: it uses the criterion of Welch (1947, equation 25) with
the degrees of freedom of his equation 26, the sample variances standing for
the unknown ones. Welch proposes a slightly different estimate of those degrees
of freedom (his equation 29); the form used here is the usual one and the one
SciPy implements, against which `direction_verdict_groups` is checked. The prediction and its rule do not depend on the
article; only the result does.

**Test 5.** Its gain from temperature to current is a parameter of that test
alone, for both models, and is counted apart (`TEST_5_ONLY`). Its link from the
selector to reported pain is an auxiliary assumption, stated as one. Its
brainstem mask is three nuclei of a published atlas, named in advance. It
returns no verdict.

**Test 2 loses a data set and gains a control.** The IBL task has no missed
trial, so test 2 runs on Steinmetz et al. alone. That article reports that
activity before the stimulus predicts whether the animal responds; a gain that
fluctuates across trials would do the same in the brainstem, and model B as
simulated has a constant gain and so cannot show it. Scores are therefore taken
on activity minus its pre-stimulus baseline, and the baseline separation is
reported apart. Checked by simulation on a model B whose gain is drawn per
trial (s.d. 1, 3 and 10 pA around 60 pA, three seeds of 200 trials): the raw
brainstem signal then separates detected from missed trials (AUC 0.38 to 0.43
at 10 pA), and removing the baseline returns it to 0.50 exactly while leaving
the separation of model A unchanged. That model B is an exploration, not a
model of the repository.

**Test 2 is weak for A, and says so.** The same simulation gives model A an AUC
of 0.47 to 0.59 at 125 ms and above 0.74 only at 500 ms, and the mice move from
125 ms. The movement-free window is kept because the model predicts an order
and not absolute times, but an inconclusive result there is weak evidence
against A. A reading up to each trial's movement onset is reported without a
verdict.

**Test 3 is not blind.** The abstract of Minert and Devor (2016) states the
sign of the result, and it was read before the prediction was written; model A
derives from the proposal of the same group. Test 3 is therefore a check that
each model reproduces a published sign. It stays in the family of three tests
for the level of the intervals, which is the conservative choice. The text of
the article was read on 2026-12-29, after the rule was written and before the
prediction file was committed; the doses of lesioned animals are in its
figures, which are left unread until that commit.

**What this does not settle.** The number of animals the rules of test 1 keep is
unknown until the data are opened, and may be below three. The values of
Minert and Devor are still to be read, and the extraction of the target values
of the switch from their figures stays open with them.

Sources added: Edlow BL, Olchanyi M, Freeman HJ, et al. Sci Transl Med
2024;16(745):eadj4303. doi:10.1126/scitranslmed.adj4303. Welch BL. Biometrika
1947;34(1-2):28-35. doi:10.1093/biomet/34.1-2.28 (article read, section 4, equations 25 to 29).

## 34. The table of Mysore and Knudsen does not fix the selector (2026-12-29)

The supplementary table of Mysore and Knudsen (2012), Table S1, was obtained
and read. It was expected to turn the reciprocal and divisive coefficients of
the selector into values read from the literature (decision 16b and
`predictions/parameter-budget.md`). It does not, for three reasons.

1. **Not the same form of inhibition.** Their circuit has four coefficients:
   d_in and r_in act inside the response function, on its half-saturation
   (input division), d_out and r_out divide its output (their equations 3, 4, 6
   and 7). The selector here divides the output only, in both lines. Its `r`
   has the form of their r_out and its `lambda` that of their d_out. Their
   switch-like, adaptive behaviour rests mainly on r_in, 0.84 in four panels
   out of five, which has no counterpart here.
2. **Not the same units.** Their coefficients multiply the activity of an
   inhibitory unit that runs from 5 to 20 or 25 spikes per second (m and h of
   the table); here they multiply the rate returned by equation 22 of Klatzmann
   et al. for a current in pA.
3. **Not one value.** The table gives the values behind five panels of their
   figure 6: d_in 0.25 or 1.65, d_out 0.08 to 0.9, r_in 0.05 or 0.84, r_out
   0.01 or 0.045. They are illustrations of a range of behaviours, not an
   estimate.

**Correction of decision 16b.** It says that lambda = 1 "lies inside the
published range d_in in [0, 3]". The range is published (d_in in [0, 3] and
d_out in [0, 0.24] were the ranges tested), but lambda has the form of d_out,
not of d_in, and by reason 2 neither number can be compared with it. The
sentence is withdrawn; the module says so.

**Consequence.** `r` = 26.5 and `lambda` = 1 stay values chosen in this project
against two published targets, and stay counted. Model A keeps five free
parameters against three. Adopting their full circuit would add input division
and seven numbers, and would break rule 1, one transfer function for both
models; it is not done.

Source: Mysore SP, Knudsen EI. Neuron 2012;73(1):193-205.
doi:10.1016/j.neuron.2011.10.037, article and supplement (author manuscript in
PubMed Central, PMC3263974), both read.

## 35. What counts as a missed trial, decided after the data were opened (2026-12-29)

The frozen file of test 1 describes a missed trial twice: "stimulus present, wheel
not turned" in the confirmatory outcome, and "no wheel movement of any kind from -50
to 400 ms around stimulus onset" in rule 2. On the data of Steinmetz et al. (2019)
the two differ. Many trials are still for 400 ms and end with a registered turn
later: 83 one-sided trials are still in the session of Hench on 2017-06-17, and 25
of them have no registered response.

Verdict of record: a missed trial is still from -50 to 400 ms and has no registered
response (`trials.response_choice` equal to 0). Reasons:

- It is the only reading that satisfies both sentences of the frozen file.
- The test asks whether the brainstem carries the side of a stimulus the animal did
  not act on. A trial answered after 400 ms was acted on.
- It is the stricter reading. It keeps fewer trials and fewer animals, so choosing it
  after seeing the counts cannot favour a verdict for either model.

This choice was made on 2026-12-29 after the trial and neuron counts were seen. No
decoding score under the reading of record existed then; the scores of two sessions
under the other reading had already been printed. The other reading,
stillness alone, is reported beside it in every result file as a secondary analysis
without the status of a verdict.

Consequence for test 1: the rule of record keeps 2 sessions from 2 animals with both
the midbrain reticular nucleus and primary visual cortex, below the three animals
the frozen rule requires. The confirmatory outcome is inconclusive on this data set,
as the frozen file states for that case. The bound written before the data (6 to 9
sessions) was too high: it did not count that primary visual cortex is recorded in
only 6 of the 11 sessions with the nucleus.

Also left open by the frozen files and set in `analysis/decoding.py` before any score
was computed: penalties of 0.01, 0.1, 1, 10 and 100; fewer inner folds when a class
has fewer than five training trials; one cross-validation run per permutation of the
null; the default solver of scikit-learn 1.10 for the L1 penalty, because liblinear,
used by the IBL article, is deprecated in that version; for test 2, labels permuted
within stimulus condition.

Two secondary readings announced by the frozen files were coded after the scores of
the first run had been read, so their details are not blind. Neither carries a
verdict. For the replication of test 1 on detected trials: the trial counts of rule 4
(12 trials, 5 on each side) applied to detected trials. For the second reading of
test 2: rates over the window of each trial, rescaled to the 125 ms of the first
reading, and windows of missed trials drawn with seed 20261229.

The arousal covariate named in both files (pupil or running) is the mean pupil area
over the 200 ms before the stimulus, regressed out of the spike counts inside each
training fold (`scripts/arousal_steinmetz.py`). Blinks are not removed, most sessions
having no blink file. It was coded after the scores of the first run had been read and
carries no verdict. Running is not used: missed trials have no wheel movement by
construction.

## 36. The replication of test 1 on the IBL data: what the frozen file leaves open (2026-12-29)

The frozen file of test 1 fixes the rules of the replication on the IBL Brain-Wide Map:
sessions of at least 400 trials, first movement between 0.08 and 2 s, regions with at
least 5 well-isolated neurons in the session and 20 over all sessions, side of the
stimulus on detected trials, window from 0 to 125 ms, first movement at 125 ms or
later, null of 200 pseudo-sessions. The points below are not in it. All were set on
2026-12-29, after the tables of units and trials had been read and counted and before
any decoding score of this data set existed. The replication is not confirmatory and
carries no verdict of record.

- Tables. The units and trials are those of the aggregate `2023_Q4_IBL_et_al_BWM_2`,
  the only one the public bucket serves without an account (459 sessions, 699 probes,
  139 animals). The later tables named by the code of the article are not served there.
  The table of trials has the MD5 that code expects; the table of units does not, so
  the unit counts are those of the 2023 sorting and can differ from the article.
- Well-isolated neuron: a unit that passes the three quality metrics of the release
  (`label` equal to 1), the definition of the article.
- Region: the acronym of the Allen atlas carried by the table. The tegmental nuclei
  have no subdivision there. For the control the layers of primary visual cortex
  (VISp1 to VISp6b) are merged; VISpm, VISpl and VISpor are other areas.
- "20 over all sessions" is read as 20 well-isolated neurons summed over the sessions
  that have at least 5.
- Detected trial: stimulus contrast above zero, correct choice, and the first-movement
  bounds of the frozen file. Trials at zero contrast have no stimulus to detect.
- Trial floor: 12 detected trials with at least 5 on each side, as for the detected
  trials of Steinmetz et al. (decision 35). No session falls below it.
- Pseudo-sessions: 90 trials at a probability of 0.5, then blocks at 0.2 or 0.8, the
  first drawn at random, with lengths from an exponential of scale 60 truncated to the
  open range 20 to 100 (IBL et al. 2021, eLife 10:e63711, and the function
  `generate_pseudo_blocks` of the laboratory's library, read on 2026-12-29). The side
  of each trial is drawn from the block probability. A pseudo-session covers every
  trial of the session and is then cut to the detected trials. Contrast is not drawn:
  the label is the side alone, and the generative process draws it independently. A
  pseudo-session with fewer than 5 detected trials on one side cannot be
  cross-validated and is drawn again; the number of redraws is reported.
- One stream of pseudo-sessions per session, seeded by 20261229 and the rank of the
  session, shared by the regions of that session.
- Control: primary visual cortex is read only in the animals that have the midbrain
  reticular nucleus, since the rule pairs the two within animal.
- Units are matched to the spike files by their identifier, not by the column
  `cluster_id` of the table. In a spike file a unit carries the number of its row in
  the file of identifiers of the sorting. On 620 of the 699 probes of the table
  `cluster_id` is that row. On the other 79 it is the column of the same name of the
  table of metrics of the sorting, whose numbers rise with the row but skip values; the
  spike counts of that table, taken by row, are those of the aggregate on all 79. On
  the 34 of these probes that test 1 reads, the row gives back the published spike
  count of each of the 20,506 units and `cluster_id` of 23
  (`data/check_ibl_cluster_numbers.py --spikes`, run on 2026-12-30). The download
  script checks the spike count of every unit it keeps and stops on a difference, so
  no score depends on `cluster_id`.
  One probe is described by a dated revision of the sorting and not by the first one;
  the script takes, for each probe, the sorting whose identifiers are those of the table.
- The spike files of a probe are deleted once the counts of its kept units are
  written (`data/download_ibl.py`): together they exceed the free disk. Each is checked
  against the MD5 of the release before it is read.
- The parabrachial nucleus is counted for coverage only. No frozen file names it.
- Movement: the frozen bound, first movement at 125 ms or later, is the only control.
  On detected trials the side of the stimulus is the side of the coming turn, so the
  score does not separate a sensory signal from the preparation of the movement.
  Missed trials are too few in this task to repeat the confirmatory outcome: 901
  trials with a stimulus and no choice over 459 sessions.

Added on 2026-12-30, after the scores of the replication had been read: the arousal
covariate the frozen file names (`scripts/arousal_ibl.py`), as a secondary analysis
without a verdict.

- Arousal is the pupil diameter of the left camera, the smoothed column of the
  release, in the file the cache marks as the default revision, averaged over the
  200 ms before the stimulus: the window used on Steinmetz et al. The mouse does not
  run in this task, so running is not an alternative.
- The release leaves the smoothed diameter empty where its own quality criterion
  fails. Those frames are not replaced by the raw diameter. A detected trial without
  a diameter is left out, and a session enters when the trials that remain pass the
  floor above; 7 of the 115 sessions have no pupil file. The numbers left out are
  reported.
- The diameter is regressed out of the spike counts inside each training fold, and
  the pseudo-sessions are those of the replication, cut to the trials kept.
- The change brought by the covariate is measured against the score without it on the
  same trials. A session that loses no trial keeps the score of the replication; the
  others are scored again on the trials kept. This comparison, and the rule of the
  test applied to those scores, were added after the scores with the covariate had
  been read.

## 37. Test 6 on DANDI 000458: what is measured, set before any file was opened (2026-12-29)

Test 6 is a calibration test and its frozen file states the outcome for the models:
neither gives a late response to a 20 ms pulse, and model A gives none below about
100 ms. The frozen file fixes no rule for the data. The data are therefore used for
one question only: is the response the models must reproduce present in the
recordings (a late, widespread response when awake, gone under isoflurane, with the
early response preserved)? No verdict between A and B is drawn.

Set on 2026-12-29 from the metadata of the archive and the text of Claar et al.
(2023, eLife 12:RP84630), before any file was opened:

- Sessions: the six whose file holds the EEG and no Neuropixels data (no "Units" and no
  "LFP" among the measured variables of the asset), 3.49 GB of 361.5 GB. The measure is
  taken on the EEG, which every session has; the other eighteen files weigh 11.7 to
  27.3 GB each. This is a choice of convenience on file size, declared as such. The
  article reports that the late component depends on the depth of the stimulation;
  the depth of these six sessions is read from the files and reported.
- Trials: electrical stimulation, at the highest current of the session, in the awake
  epoch and in the epoch of maintained isoflurane. The other currents are reported
  beside it. Awake trials are not split by running.
- Signal: for each electrode, the mean over trials of the EEG from -2 to 2 s around
  the pulse, each trial referred to its own mean over the 2 s before the pulse. As in
  the article, the samples from 0 to 2 ms are replaced by those from -2 to 0 ms, and
  the global field power is the standard deviation across electrodes at each sample,
  expressed in standard deviations of its values over the 2 s before the pulse.
- Windows: early, 2 to 50 ms, around the first peak the article places near 25 ms;
  late, 200 to 500 ms, the window of the frozen file; and 150 to 300 ms, the window
  in which the article places the rebound, reported beside the late one because the
  article puts the second peak near 180 ms, before the frozen window opens.
- Statistic: the mean of the standardised global field power in each window, one
  value per session and state. A response counts as present in a session above 3, the
  threshold of the article. Across animals: Student interval at 98.75% (decision 32)
  of the awake value, of the isoflurane value and of their difference.
- Spatial extent: the number of electrodes whose root mean square over the window
  exceeds three times their root mean square over the 2 s before the pulse.

Amended the same day, after the tables of trials of the first files had been read and
before any EEG sample was: the six files without Neuropixels data were downloaded
whole (3.49 GB), and the first ones opened stimulate the superficial layers, where the
article reports no late component. A choice by file size would therefore have picked
sessions in which the response is not expected. The choice of sessions is replaced:

- All 24 sessions are read, over HTTP, without downloading the files: the tables of
  trials and electrodes, and the EEG from -2 to 2 s around each electrical pulse
  (`data/download_dandi_000458.py`). The six whole files are no longer used.
- Reference reading: stimulation of the deep layers, the condition in which the article
  describes the late response. Stimulation of the superficial layers is reported
  beside it. Depth and target are read from the table of trials of each session.
- Trials flagged invalid by the data set are left out. An animal with two sessions
  counts once, by the mean of its sessions.
- A pulse is placed at the first EEG sample at or after the start of its trial. A
  trial is left out when its 4 s run off the recording or across a pause in it; one
  session holds a pause of 102 s, found when its sampling rate came out wrong.
- Awake trials on which the animal is not running are reported beside all awake
  trials, the article finding the late component reduced during running.

## 38. Test 4 on the source data of Mashour et al.: what is measured (2026-12-30)

The frozen file of test 4 names the measure, the order in which simple and executive
functions return, and no way of computing it. It states that the two models agree, so
no verdict between A and B is drawn (tests 4 to 7 return none). What follows was set
after the article had been read (Mashour et al. 2021, eLife 10:e59525) and after the
two tables had been opened for their structure only: column names, group sizes,
testing times, missing cells, and the rows of the first testing time as they print at
the head of the file. No time course had been read.

Data: the source data of Figure 2 (accuracy) and of Figure 3 (speed), both
standardised by the authors. Each holds 60 participants in two groups of 30, a
baseline and seven testing times from 0 to 3 h after the return of consciousness, for
six tests, with no missing cell.

- Group: the tables code the group as 0 or 1 without a legend. The anaesthetised
  group is taken to be the one whose mean change from baseline at time 0, over the
  twelve series, is the lower. Higher is taken to mean better for accuracy and for
  speed, the article reporting a drop of both at the return of consciousness. The
  script stops if the anaesthetised group is not below its baseline at time 0 in every
  series.
- Deficit: for a participant, a test and a time, the score minus the participant's
  baseline, minus the mean of the same change in the control group at the same time.
  The control group is there to remove the learning that comes with repeated testing,
  which is the use the article makes of it.
- Time of return: the first testing time at which the deficit of the participant is
  zero or above. A participant who has not returned at 3 h is counted as such and
  enters the differences at 3.5 h, the time the next session would have had, which is
  a lower bound. Accuracy and speed are kept apart, as in the article.
- Executive function: Abstract Matching, the test the article calls a test of
  executive function and on which it placed its own hypothesis. Simple functions:
  Motor Praxis (sensorimotor speed) and the Psychomotor Vigilance Test (reaction time).
  The Fractal 2-Back, a test of working memory the article ties to the dorsolateral
  prefrontal cortex, is reported beside Abstract Matching without the same status. The
  two other tests are reported in the tables only.
- Statistic: the difference of the times of return within each anaesthetised
  participant, Abstract Matching minus each simple test, on accuracy and on speed,
  that is four differences. For each, the Student interval at 98.75% of its mean
  (decision 32), which keeps the four together at 5%, and the numbers of participants
  in whom Abstract Matching returns earlier, at the same session and later, with the
  two-sided sign test on the untied ones, the times being few and bounded.
- Reading against the frozen rule: executive functions return after simple ones when
  an interval lies wholly above zero. Otherwise the result is the one the frozen file
  calls compatible with both models.

The article fits a damped exponential in a non-linear mixed model and draws the
times of return from its posterior. That analysis is not repeated: under that model a
time of return does not exist when the fitted curve does not come back to baseline,
which the article reports for most draws of two series, and the first session at or
above the controls needs no model. The probabilities the article prints are quoted
beside the results; they are not recomputed.

The link from a test to areas of the cortex is the article's and stays an
interpretation, as the frozen file says.

Added the same day, after the intervals had been read: the Student interval takes
the mean change of the controls as known, although it is estimated on 30
participants and enters every time of return. A percentile interval at the same
level is therefore printed beside it, from 10,000 draws in which both groups are
drawn again with replacement (seed in `scripts/test4_mashour.py`). It was not
planned, it does not replace the interval set above, and it is the wider of the two.

## 39. Test 7 on ds006623 and ds003171: what is measured (2026-12-30)

Test 7 is a calibration test. Its frozen file names the measure: the dose at which
the response to a stimulus is lost, the dose at which it returns, and their
difference. It fixes no rule for the data and says that only the presence of an
asymmetry is compared, the dose being a conductance in one model and a drive in the
other. No verdict between A and B is drawn.

Set after the descriptor of the data set had been read (Huang et al., Scientific
Data 13:127, doi:10.1038/s41597-025-06442-2) and after the files had been listed and
their layout read: names, numbers of rows and columns, the headers of the two tables,
and the times of loss and return of the first participant. No concentration had been
read.

ds006623, 26 volunteers:

- Response: the squeeze of the hand on the instruction to squeeze, which is the
  response the data set itself uses. Its loss is the first instruction left without a
  squeeze while propofol rises, and its return the first squeeze after that while
  propofol washes out. Both times are taken from the table of the authors
  (`derivatives/LOR_ROR_Timing.csv`), in volumes of the second and third task runs.
  They are not derived again from the force traces, which would need a threshold on
  the force that the descriptor does not give.
- Dose: the effect-site concentration of propofol computed by the infusion software
  from the Marsh model, one value per volume, read at the volume of the loss in the
  second run and at the volume of the return in the third. The plasma concentration
  of the same model is reported beside it. Neither is a measured concentration.
- Statistic: for each participant the dose at loss minus the dose at return, and
  across participants the Student interval at 98.75% of its mean (decision 32), with
  the number of participants in whom it is positive. An asymmetry in the direction
  the frozen file states is present when the interval lies wholly above zero.
- Images: none is read. The measure of the frozen file is a dose at a behavioural
  event, and the tables that give it weigh 9 MB of the 1578 GB of the data set with
  its derivatives.

Limits known before the values are read. The concentrations come from a
pharmacokinetic model for the average adult. The rise is a staircase of 0.4 ug/ml
every five minutes and the fall an unassisted washout, so loss and return are not
read at equilibrium between plasma and brain, and a model that misjudges that lag
produces a difference between the two doses without any asymmetry in the brain. The
protocol also stops the rise one step above the loss, which bounds the dose at loss
by the size of a step.

ds003171, 17 volunteers: the files hold an anatomical image, a diffusion image and
functional images of rest and of a story heard at four levels (awake, light sedation,
deep sedation, recovery). They hold no dose, no response of the participant and no
event: the tables of events are empty and the list of participants has one column. A
dose at loss and a dose at return cannot be read there, and the asymmetry of the
frozen file cannot be measured on it. What the images could show, the response of the
auditory cortex to the story present, absent and present again across the four
levels, needs a full preprocessing of unprocessed images, with choices the frozen file
does not make. It is not done here and is reported as not done.

Added the same day, after the concentrations had been read. Six participants have no
time of return in the table of the authors: the interval of record is taken on the
twenty who have one, and a second reading gives the six the concentration at the last
volume of the run, above which the return did not happen, as a lower bound of their
difference. The series at the volume of the loss is above the target the authors list
for the loss in most participants, so the difference is also computed with that
listed target as the dose at loss. Neither reading was planned.

## 40. Test 5 on CoSpine: what is measured (2026-12-30)

Test 5 is exploratory and returns no verdict. Its frozen file fixes the quantity, the
variance of reported pain explained on held-out subjects by brainstem activity beyond
frontal and insular activity, and the reverse, each with a Student interval over
subjects at 98.75%, and the brainstem mask. It does not fix how activity is read from
the images. What follows was set after the description of the data set, its table of
participants, the events of two participants and the geometry of one image had been
read, and before any image was analysed.

Data: OpenNeuro ds005883, version 1.1.1, 39 adults. Each receives heat at one
temperature of their own, about fifteen times, for 4 s, and rates pain intensity from
0 to 10 after each stimulus. Temperature is constant within a participant, so "at
equal temperature" is read as: within participants, across their trials.

- Images: the preprocessed functional images of the brain that the data set provides
  (distortion and physiological noise corrected by its authors), in the space of each
  participant, 1.5 by 1.5 by 4 mm, one volume every 2.68 s. The images of the spinal
  cord are not read.
- Regions. Brainstem: the mask of the frozen file, the union of the
  pedunculotegmental nucleus, the laterodorsal tegmental nucleus and the midbrain
  reticular formation of version 2.0 of the Harvard Ascending Arousal Network Atlas.
  Frontal: the middle frontal gyrus, and insular: the insular cortex, both sides, of
  the Harvard-Oxford cortical atlas thresholded at 25%. The middle frontal gyrus is
  taken because the frontal area the model reads for ignition, 9/46d, is dorsolateral.
- From the atlas to the participant: the anatomical image is aligned to the template
  of the atlases (MNI152, sixth generation, 2 mm) by an affine then a diffeomorphic
  registration, and the mean functional image to the anatomical image by a rigid one,
  all with DIPY and its default metrics (mutual information, then cross-correlation).
  The masks are carried to the functional image by the inverse. A region counts in a
  participant when it holds at least five voxels inside the image.
- Activity of a trial: the mean signal of the region, in percent of its mean, is
  regressed on one regressor per heat stimulus (4 s, convolved with the two-gamma
  response of SPM), one for the rating periods, and a cosine drift with a cut-off of
  128 s. The coefficient of a stimulus is the activity of that trial.
- Statistic: ratings and activities are standardised within each participant. A
  linear regression of the rating is fitted on the trials of all participants but
  one, and its squared error is taken on the trials of the one left out, for three
  sets of predictors: frontal and insular; brainstem; all three. For each participant
  left out, the variance explained by the brainstem beyond the cortex is the error of
  the cortical set minus that of the full set, over the variance of the ratings; the
  variance explained by the cortex beyond the brainstem is the error of the brainstem
  set minus that of the full set. Each comes with its Student interval at 98.75%.
- Left out, and counted: a participant whose ratings do not vary, or who lacks a
  region.
- Beside the mask of record: each of the three nuclei alone and the other nuclei of
  the atlas, one by one, as the frozen file asks; and the same statistic with the rank
  of the trial added to every set, because ratings and signal can both drift with
  repetition without one explaining the other.

Limits known before any image is analysed. The slices are 4 mm thick and the nuclei
of the mask a few millimetres across, so the signal of the mask is that of its
surroundings as much as its own; the frozen file already says that the selector
cannot be resolved from its neighbours. The alignment is not checked by a second
method. With about fifteen trials per participant, a small share of variance is all
that can be expected from any region.

Added the same day, after the alignment had been run on one participant (sub-01)
and its images looked at, and before the signal of any region had been read:

- The anatomical image holds the neck down to the upper thorax, and an alignment
  that starts from the centres of mass put the brainstem at the edge of the
  functional image. The two images of a participant come from one session, so the
  rigid search now starts from the coordinates of the scanner, and the anatomical
  image is cut to the box of the functional image before it is aligned to the
  template. With this, the mask of record falls in the midbrain tegmentum of that
  participant on the three planes.
- A voxel of the functional image belongs to a region when the region covers at
  least half of it, the share being measured on 2 by 2 by 4 points inside the
  voxel. A voxel is 9 mm3 and the laterodorsal tegmental nucleus of the atlas 34
  mm3: this nucleus alone will not reach five voxels and is then reported as not
  measured. The mask of record is carried as one region, the union being taken in
  the template.
- The regressors are read at the middle of each volume; the table of events gives
  no slice timing.
- Two descriptions are printed before the statistic, as checks of the chain and
  not as tests: the mean response of each region to heat, and the correlation,
  within participants, between its response and the rating. Two numbers of the
  alignment are printed per participant: the correlation between the anatomical
  image carried onto the template and the template, and the size of the rigid
  correction between functional and anatomical image.

Added the same day, after the signal of the regions had been written for 38
participants and before any of it had been read or any statistic computed. The
preprocessed functional image of sub-37 has lost its position in the scanner: its
header holds a placeholder matrix, marked as such, where the 38 others hold the
matrix of the scanner. In those 38 the preprocessed image is the unprocessed one
without its lowest slices, and its matrix is that of the unprocessed image moved up
by the number of slices dropped, with no difference at all. The same rule gives the
matrix of sub-37 from the header of its unprocessed image, which is downloaded for
this. No file of the data set is changed.

Added on 2026-12-31, after the result of test 5 was known. The alignment was run
again for every participant and the mask of record looked at on the three planes of
each: it lies in the midbrain tegmentum in the 39. A second alignment, with ANTs, was
then added as a check (`scripts/test5_cospine_ants.py`), not as a second test: the
result of record stays that of the alignment set before the data. ANTs also misplaced
the regions in four participants while the anatomical image held the neck, and is run
on the image cut to the box of the functional image, 15 mm wider. It repeats itself
only with its seed set and on one thread. ANTsPy 0.6.3 asks for a SciPy older than
the one pinned here, so it is run in an environment of its own and is not a
dependency of the project.

## The noise trap, and the guard now in place

An earlier measurement was wrong and had to be redone.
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
sweep itself is kept in `scripts/preparation/balayage_bascule.py`.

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
  established from the published information. The settings of the authors' code taken
  together are the closest found so far: divided spine counts, unrounded local
  coupling, a 252.03 pA threshold and the connectivity options below. With them the
  rate is 0.21 [0.19, 0.23] at 200 pA and 0.76 [0.73, 0.78] at 500 pA, against 0.08
  [0.07, 0.10] and 0.68 [0.65, 0.70] with the settings used here (1200 trials each,
  G_I from the code in both; `scripts/detection_code_settings.py`). Figure 2B quotes
  about 20% and 80%. This comparison was
  made after seeing the gap, and the two intensities are a guess: the authors have been
  asked for them. S. Froudist-Walsh advised following the code where it differs from
  the article (email, 2026-12-22). The settings here are unchanged until they reply.
- The article reports hit trials at approximately 40 Hz in the late frontoparietal
  network. Here hits settle near 30 Hz in 9/46d. Over 49 hits at 500 pA, 15 of the 40
  areas stay above 15 Hz, with a median of 29.4 Hz and a maximum of 44.1 Hz (OPRO).

Using pooled counts, a logit link and no SUB or PIR in `data/build_connectivity.py`,
which matches the connectivity file of the authors, leaves the plateau unchanged when
it is the only change: no
rate moves by more than 0.01.
