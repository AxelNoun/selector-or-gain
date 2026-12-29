# Test 2: temporal order

Status: **frozen on 2026-12-29**, by the commit that adds this file; not modified afterwards.

Date written: 2026-12-27
Commit of the models used: 4a90388
Dataset: Steinmetz et al. 2019, the only one of the two with missed trials (in
the IBL task the mouse must turn the wheel). Not opened.
Species: mouse

## Measure

The first time after stimulus onset at which detected and missed trials can be
told apart (area under the ROC curve above 0.75, held for 50 ms), computed
separately for brainstem units, primary sensory cortex and frontal cortex.

## Prediction of model A

The separation appears in the brainstem before the frontal ignition, by tens of
milliseconds, and at about the same time as in sensory cortex. Simulated in
closed loop at 135 pA on both streams plus 1 pA, 200 trials per seed, about half
detected, script `ordre_temporel.py [seed]`:

| Seed | Brainstem (selector) | V1 | Area 9/46d |
| --- | --- | --- | --- |
| 20261227 | 520 ms | 550 ms | 560 ms |
| 1 | 515 ms | 535 ms | 585 ms |
| 2 | 545 ms | 555 ms | 635 ms |
| 3 | 555 ms | 565 ms | 600 ms |

The brainstem leads area 9/46d by 40 to 90 ms and V1 by 10 to 30 ms. The lead
over V1 is small and at the 5 ms resolution of the recording it should not be
relied on: the brainstem reads the sensory cortex in this model, so it cannot
lead it by construction. The claim that can be tested is brainstem before
frontal cortex.

## Prediction of model B

The brainstem signal does not separate detected from missed trials at any time:
in the model it is a constant, so its AUC is 0.5 by construction. The separation
appears in cortex only.

## Decision rule

The rule is that of decision 31 of `docs/decisions.md`, in two stages.

Stage 1, does the brainstem separate detected from missed trials at all
(`presence_verdict`). Score: null-corrected balanced accuracy of detected
against missed trials, decoded from tegmental units; positive control: the same
score in secondary motor cortex, in the same animals. Verdict "for B" ends the
test for B; "inconclusive" ends it as inconclusive.

Stage 2, only after "for A" at stage 1 (`direction_verdict`). Quantity: the
latency in frontal cortex minus the latency in the brainstem, per session in
which both are recorded, averaged per animal. Interval above zero: for A, the
brainstem leads. Below zero: for B. Containing zero: inconclusive.

Every interval is a Student interval on animal means, two-sided at 98.75%
(decision 32). The
simulated lead of 40 to 90 ms is reported beside the measured interval but does
not enter the verdict: only the order is predicted.

## Inclusion rules and window

Those of test 1 for Steinmetz et al. (sessions, trials without early movement,
units, at least 13 units per region), with the midbrain reticular nucleus and
secondary motor cortex in the same session and at least 12 detected and 12
missed trials. Detected trials move from 125 ms on, so every score and latency
is read between 0 and 125 ms after stimulus onset. If no region separates the
two kinds of trial in that span, the test is inconclusive.

## Controls

Engagement before the stimulus. Steinmetz et al. report that activity before
stimulus onset already predicts whether the animal will respond. A gain that
fluctuates from trial to trial, which model B as simulated does not have, would
produce exactly that in the brainstem. Every score therefore uses activity
minus its mean over the 200 ms before the stimulus, and the separation carried
by that baseline alone is reported beside it, without a verdict. A separation
that is present only in the baseline is not a result for A.

This control was checked on a model B whose gain fluctuates, which is not a
model of this repository. One stimulus at threshold, 122 pA, gain drawn per
trial around 60 pA, three seeds of 200 trials (20261227, 1 and 2), script
`test2_gain_fluctuant.py [seed] [stimulus] [s.d. ...]`. AUC of detected against
missed trials from the brainstem signal:

| Model | Detected | Raw | Baseline removed, at 125 / 200 / 500 ms |
| --- | --- | --- | --- |
| B, gain s.d. 1 pA | 99 to 106 | 0.42 to 0.51 | 0.50 / 0.50 / 0.50 |
| B, gain s.d. 3 pA | 98 to 105 | 0.41 to 0.48 | 0.50 / 0.50 / 0.50 |
| B, gain s.d. 10 pA | 92 to 104 | 0.38 to 0.43 | 0.50 / 0.50 / 0.50 |
| A | 125 to 127 | same as right | 0.47 to 0.59 / 0.53 to 0.65 / 0.74 to 0.82 |

A fluctuating gain does separate the trials in the raw brainstem signal, at
every time including before the stimulus, and removing the baseline brings it
back to chance exactly; the separation of model A is untouched by the removal.

## Sensitivity, stated before the data

The same simulation shows what this test can and cannot see. In model A the
brainstem separates the trials late: its AUC is 0.47 to 0.59 at 125 ms and
passes 0.74 only at 500 ms, because the simulated ignition is slow (see
below). The mice move from 125 ms. If the timescale of the model held in the
mouse, stage 1 would be inconclusive under A in the window from 0 to 125 ms.
The model predicts an order, not absolute times, so the window is kept: it is
the only one free of movement on every trial. An inconclusive result here is
therefore weak evidence against A. A second reading, without a verdict, extends
the window of each detected trial to 25 ms before its movement onset and gives
each missed trial the window of a detected trial of the same session drawn at
random with a fixed seed.

Matched movement and arousal, as in test 1. The latencies above come late
(over 500 ms) because the simulated stimulus is at threshold and sustained; only
the order is predicted, not the absolute times. A thalamic selector, the third
outcome, would also lead the frontal cortex: this test does not separate a
brainstem selector from a thalamic one.
