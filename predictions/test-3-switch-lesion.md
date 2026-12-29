# Test 3: lesion of the switch

Status: **frozen on 2026-12-29**, by the commit that adds this file; not modified afterwards.
Not a blind test: see "What was known".

Date written: 2026-12-27
Commit of the models used: switch at 7fd0e77, GABA-A factor of model B at 9d38917
Dataset: published figures of Minert and Devor (lesion extent against the dose
of pentobarbital needed); no dataset to download
Species: rat

## What was known

The direction of the published result was known before this file was written:
the abstract of Minert and Devor (2016) states that the lesion raises the dose
of pentobarbital needed. Model A was built on the proposal of the same group,
so its agreement with that result is expected and weighs little. The test is a
check that each model, as specified, reproduces a published sign; it can count
against a model and can hardly count for one. The text of the article was read
on 2026-12-29, after the rule below was written and before this file was
committed. Its text gives the doses of intact animals only (mean and standard
error, 24 rats); those of lesioned animals are in its figures, which were not
read before the commit. The rule was not changed after the reading.

## Measure

The anaesthetic dose needed for loss of responsiveness, as a function of the
extent of a lesion of the mesopontine tegmental anaesthesia area, relative to
the intact animal.

## Prediction of model A

A partial lesion **raises** the dose needed, in proportion to its extent, without
coma. In the switch of model A a lesion reduces one coupling strength, and the
upper threshold of the bistable window rises to 300% of its intact value at 80%
lesion, 389% at 90% and 433% at 92.75%; the switch is abolished only at 94.53%.
Source: `tests/test_switch.py` and decision 10.

Variant A-prime (decisions 29 and 30) predicts the same doses, because its
switch is the switch of model A. Simulated with the dose raised in steps of 0.1
mV: the response to 250 pA is lost at 2.6 mV with the intact switch, 4.1 mV at
40% lesion and 7.4 mV at 80%, for a factor of 1.2 or 1.5 and on three seeds of
20 trials (script `variante_autres_tests.py [seed]`). All trials ignite while
the switch is on and none once it is off.

## Prediction of model B

A lesion **lowers** the dose needed. In model B the brainstem is an arousal node:
a lesion of a fraction f removes that fraction of the vigilance current, and the
dose is the smallest GABA_A factor at which a 250 pA stimulus no longer ignites
area 9/46d. Simulated without noise, vigilance 60 pA, script `lesion_b.py`:

| Lesion | Vigilance left | GABA_A factor needed | Relative to intact |
| --- | --- | --- | --- |
| 0% | 60 pA | 1.465 | 100.0% |
| 25% | 45 pA | 1.383 | 94.4% |
| 50% | 30 pA | 1.301 | 88.8% |
| 75% | 15 pA | 1.223 | 83.5% |
| 100% | 0 pA | 1.148 | 78.4% |

## Decision rule

The two models predict opposite signs, so the rule is the directional one of
decision 31 of `docs/decisions.md` (`direction_verdict`). Quantity: the
logarithm of the ratio of the dose needed in lesioned animals to the dose needed
in intact animals. Interval above zero, two-sided at 98.75%: for A. Below zero:
for B. Containing zero: inconclusive.

The form of the interval was fixed before the article was in hand, for every
shape its data can take, in this order of preference:

1. The same animals before and after the lesion: Student interval on the
   logarithm of each animal's ratio (`direction_verdict`).
2. Lesioned and intact groups with a value per animal, or with mean, standard
   deviation and group size: interval on the difference of the mean doses,
   lesioned minus intact, without assuming equal variances (Welch 1947;
   `direction_verdict_groups`). The sign of that
   difference is the sign of the logarithm of the ratio.
3. Values given only in a figure: read from the figure once, by digitisation,
   the reading error reported with the values; then as in 1 or 2.
4. Neither a spread nor group sizes: no interval can be built and the test is
   inconclusive.

A standard error is converted to a standard deviation with the group size the
article gives. If several doses or anaesthetics are reported, the confirmatory
one is pentobarbital, the agent named in the measure, at the end point the
article calls loss of the righting reflex or its equivalent; the others are
reported without a verdict.

## Controls

The test speaks to the switch, not to the selector: a result for A here says
nothing about content selection. The "dose" of the two models is not the same
quantity, a drive in mV for A and a conductance factor for B, so only the sign
and the monotonicity are compared, not the magnitudes.
