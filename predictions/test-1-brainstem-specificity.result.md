# Test 1: specificity of the brainstem signal, result on Steinmetz et al. 2019

Date: 2026-12-29
Prediction file: `test-1-brainstem-specificity.md`, frozen by commit 360b2c8.
Commands: `python data/download_steinmetz.py`, then
`python scripts/steinmetz_inclusion.py` and `python scripts/test1_steinmetz.py [jobs]`.
Data: Steinmetz et al. 2019, doi:10.6084/m9.figshare.9974357.v3, CC BY 4.0.
The IBL replication is in the last section, with its own commands.

## Verdict

Inconclusive. The frozen rules keep 2 sessions from 2 animals with both the
midbrain reticular nucleus and primary visual cortex; the rule requires three
animals. The data set cannot decide between A and B on this test.

## What counts as a missed trial

The frozen file describes a missed trial in two ways that differ on these data.
The verdict of record uses the stricter one: no wheel movement from -50 to
400 ms and no registered response. The choice was made after the trial counts
were seen (decision 35 of `docs/decisions.md`). The other reading, stillness
alone, is reported below without the status of a verdict.

## Sessions and animals left by each rule, reading of record

| Rule | Sessions | Animals |
| --- | --- | --- |
| Sessions of the article | 39 | 10 |
| Midbrain reticular nucleus with 13 neurons | 11 | 7 |
| and primary visual cortex with 13 neurons | 6 | 5 |
| and 12 missed trials | 3 | 3 |
| and 5 on each side | 2 | 2 |
| Variant, 12 on each side | 1 | 1 |

The bound written before the data, 6 to 9 sessions, was too high: primary
visual cortex is recorded in 6 of the 11 sessions with the nucleus.

## Scores, reading of record

Score: balanced accuracy minus the mean of the permutation null, window 0 to
200 ms.

| Session | Left / right | Reticular nucleus | Visual cortex |
| --- | --- | --- | --- |
| Hench 2017-06-17 | 13 / 12 | -0.027 | -0.006 |
| Muller 2017-01-07 | 9 / 8 | 0.330 | 0.345 |

No interval: two animals.

## Reported without a verdict

Stillness alone, 5 sessions, 4 animals:

| Session | Left / right | Reticular nucleus | Visual cortex |
| --- | --- | --- | --- |
| Cori 2016-12-18 | 11 / 18 | 0.095 | 0.480 |
| Hench 2017-06-17 | 45 / 38 | -0.004 | 0.028 |
| Muller 2017-01-07 | 20 / 43 | 0.376 | 0.397 |
| Radnitz 2017-01-08 | 7 / 9 | -0.002 | 0.414 |
| Radnitz 2017-01-09 | 9 / 10 | 0.110 | 0.513 |

Intervals on animal means at 98.75%: reticular nucleus -0.325 to 0.586, visual
cortex -0.231 to 0.915. The positive control is not above zero, so the rule
returns inconclusive at shares 0.25, 0.5 and 0.75. With 12 trials on each side,
2 sessions from 2 animals remain.

Replication on detected trials, window 0 to 125 ms, first movement at 125 ms or
later, 6 sessions, 5 animals:

| Session | Left / right | Reticular nucleus | Visual cortex |
| --- | --- | --- | --- |
| Cori 2016-12-18 | 16 / 22 | 0.202 | 0.485 |
| Hench 2017-06-17 | 57 / 24 | 0.183 | 0.085 |
| Lederberg 2017-12-07 | 22 / 32 | 0.034 | -0.053 |
| Muller 2017-01-07 | 47 / 31 | 0.391 | 0.400 |
| Radnitz 2017-01-08 | 32 / 42 | 0.277 | 0.383 |
| Radnitz 2017-01-09 | 13 / 32 | 0.384 | 0.453 |

Intervals: reticular nucleus -0.040 to 0.496, visual cortex -0.189 to 0.723.
Neither is above zero at 98.75%. On these trials the side of the stimulus and
the side of the coming turn go together, so this score does not separate a
sensory signal from the preparation of the movement.

Arousal as a covariate (`python scripts/arousal_steinmetz.py [jobs]`): mean
pupil area over the 200 ms before the stimulus, regressed out of the spike
counts inside each training fold. "Pupil": area under the ROC curve of pupil
area alone for the decoded label, 0.5 meaning no relation.

| Session | Reading of a missed trial | Pupil | Reticular nucleus | Visual cortex |
| --- | --- | --- | --- | --- |
| Hench 2017-06-17 | record | 0.603 | -0.043 | -0.058 |
| Muller 2017-01-07 | record | 0.875 | 0.188 | 0.272 |
| Cori 2016-12-18 | stillness alone | 0.389 | 0.066 | 0.477 |
| Hench 2017-06-17 | stillness alone | 0.571 | 0.049 | 0.075 |
| Muller 2017-01-07 | stillness alone | 0.564 | 0.375 | 0.374 |
| Radnitz 2017-01-08 | stillness alone | 0.381 | -0.020 | 0.390 |
| Radnitz 2017-01-09 | stillness alone | 0.611 | 0.219 | 0.459 |

In the session of Muller under the reading of record, 17 trials, pupil area
differs between left and right stimuli (0.875) and both scores fall once it is
removed (0.330 to 0.188 and 0.345 to 0.272). No interval was computed.

## Choices not fixed by the frozen file

Listed in decision 35: the grid of penalties, fewer inner folds for small
classes, one cross-validation run per permutation, the default solver of
scikit-learn 1.10, and the details of the replication on detected trials, which
were coded after the scores above had been read, as was the arousal covariate.

## What this result does not show

It is not evidence for B. The sensitivity stated before the data already made
"for B" unlikely here, and with two animals the rule was never applied. The
scores of single sessions above are descriptive and carry no test.

## IBL replication

Date: 2026-12-29. Not confirmatory, and not blind: the article of the data set
already reports the side of the stimulus in the midbrain reticular nucleus.
Commands: `python data/download_ibl.py`, then `python scripts/ibl_inclusion.py`
and `python scripts/test1_ibl.py [jobs]`; for the arousal covariate, added on
2026-12-30, `python data/download_ibl_pupil.py` and
`python scripts/arousal_ibl.py [jobs]`.
Data: IBL Brain-Wide Map, public bucket described at
https://registry.opendata.aws/ibl-brain-wide-map, CC-BY 4.0; tables of the
aggregate `2023_Q4_IBL_et_al_BWM_2`; 134 probes and 19.42 GB of spike files read.
The choices the frozen file leaves open are in decision 36 of `docs/decisions.md`.

### Coverage of the tegmentum

The release holds 459 sessions from 139 animals; all have at least 400 trials.
Of 295,920 trials, 196,574 have a first movement between 0.08 and 2 s, the same
trials as the inclusion column of the release. Sessions / animals:

| Region | Any unit | At least 5 well-isolated neurons | Such neurons | 20 over sessions | Enough detected trials |
| --- | --- | --- | --- | --- | --- |
| Midbrain reticular nucleus | 117 / 74 | 88 / 62 | 1093 | yes | 88 / 62 |
| Pedunculopontine nucleus | 19 / 15 | 12 / 10 | 172 | yes | 12 / 10 |
| Laterodorsal tegmental nucleus | 2 / 2 | 2 / 2 | 23 | yes | 2 / 2 |
| Cuneiform nucleus | 10 / 10 | 4 / 4 | 35 | yes | 4 / 4 |
| Pontine reticular nucleus, rostral | 28 / 20 | 18 / 11 | 279 | yes | 18 / 11 |
| Pontine reticular nucleus, caudal | 11 / 9 | 7 / 6 | 102 | yes | 7 / 6 |
| Parabrachial nucleus, coverage only | 26 / 22 | 6 / 6 | 78 | yes | 6 / 6 |
| Primary visual cortex | 56 / 41 | 31 / 25 | 673 | yes | 31 / 25 |

22 animals have both the midbrain reticular nucleus and primary visual cortex,
13 sessions record both. The control is scored in the 28 sessions of those 22
animals. The tegmentum is covered; the mouse counterpart of the mesopontine
tegmental anaesthesia area is not established, so no region above is that area.

### Scores

Side of the stimulus on detected trials (contrast above zero, correct choice),
spike counts from 0 to 125 ms, first movement at 125 ms or later. Score: balanced
accuracy minus the mean over 200 pseudo-sessions. Detected trials per session:
54 to 730. Intervals on animal means at 98.75%.

| Region | Sessions / animals | Mean balanced accuracy | Mean of the null | Interval of the score |
| --- | --- | --- | --- | --- |
| Midbrain reticular nucleus | 88 / 62 | 0.602 | 0.514 | 0.055 to 0.107 |
| Primary visual cortex | 28 / 22 | 0.570 | 0.513 | 0.006 to 0.121 |
| Pedunculopontine nucleus | 12 / 10 | 0.593 | 0.513 | 0.020 to 0.139 |
| Laterodorsal tegmental nucleus | 2 / 2 | 0.537 | 0.506 | none, two animals |
| Cuneiform nucleus | 4 / 4 | 0.531 | 0.507 | -0.194 to 0.243 |
| Pontine reticular nucleus, rostral | 18 / 11 | 0.606 | 0.518 | 0.023 to 0.128 |
| Pontine reticular nucleus, caudal | 7 / 6 | 0.607 | 0.514 | -0.009 to 0.211 |

No pseudo-session had to be drawn again. The score of each session is in
`results/test1_ibl_scores.tsv`.

The rule of the test, applied to the 22 animals with both regions: reticular
nucleus 0.051 to 0.150, visual cortex 0.006 to 0.121, reticular nucleus minus
half of the visual cortex 0.010 to 0.128. The rule returns "for A" at shares
0.25, 0.5 and 0.75 (differences 0.032 to 0.137 and -0.015 to 0.121). This is
not a verdict of record: the frozen file gives the replication no such status.

### Arousal as a covariate

Secondary analysis without a verdict, coded after the scores above had been
read; its choices are at the end of decision 36. Arousal: pupil diameter of the
left camera, smoothed column of the release, averaged over the 200 ms before the
stimulus and regressed out of the spike counts inside each training fold. Same
pseudo-sessions as above. The release leaves the diameter empty where its own
quality criterion fails; a detected trial without a diameter is left out.

Of the 159 scores above, 143 are computed again. 12 are left out because the
session has no pupil file (7 sessions) and 4 because too few trials keep a
diameter. In the 79 sessions kept for the midbrain reticular nucleus, 890
detected trials have no diameter. Pupil diameter alone, as the area under the
ROC curve for the side of the stimulus in those sessions: mean 0.490, from
0.311 to 0.624.

| Region | Sessions / animals | Interval of the score with the covariate | Interval of the change from the score without it, same trials |
| --- | --- | --- | --- |
| Midbrain reticular nucleus | 79 / 56 | 0.052 to 0.111 | -0.003 to 0.005 |
| Primary visual cortex | 24 / 18 | -0.009 to 0.116 | -0.017 to 0.008 |
| Pedunculopontine nucleus | 10 / 8 | -0.005 to 0.143 | -0.020 to 0.012 |
| Laterodorsal tegmental nucleus | 2 / 2 | none, two animals | none, two animals |
| Cuneiform nucleus | 4 / 4 | -0.155 to 0.225 | -0.024 to 0.046 |
| Pontine reticular nucleus, rostral | 17 / 10 | 0.025 to 0.132 | -0.013 to 0.017 |
| Pontine reticular nucleus, caudal | 7 / 6 | 0.002 to 0.216 | -0.003 to 0.021 |

The change is the score with the covariate minus the score without it on the
same trials. For the 135 scores of sessions that lose no trial, that is the
score above: same trials, same pseudo-sessions. For the 8 others it is computed
again on the trials kept (`results/arousal_ibl_same_trials.tsv`). No interval of
the change excludes zero. The score of each session is in
`results/arousal_ibl_scores.tsv`.

The rule of the test on the 17 animals left with both regions: reticular nucleus
0.058 to 0.179, visual cortex -0.014 to 0.119. The interval of the control
includes zero, so the rule returns "inconclusive" at the three shares. The
scores without the covariate give the same answer on the same trials (reticular
nucleus 0.054 to 0.174, visual cortex -0.013 to 0.130): the "for A" reported
above on 22 animals is lost with the sessions that have no usable diameter, not
with the covariate.

### What the replication shows and does not show

On detected trials the side of the stimulus is read from the midbrain reticular
nucleus within 125 ms, before the first movement, in 62 animals, and from the
pedunculopontine and rostral pontine reticular nuclei. A level common to both
sides, the signal of model B, does not give this.

It does not show a sensory signal. On these trials the side of the stimulus is
the side of the coming turn, and the only control of movement is the bound of
125 ms on its onset. The pseudo-sessions remove what the block structure of the
task predicts, not the preparation of the turn. The confirmatory outcome, on
missed trials, cannot be repeated here: 901 trials with a stimulus and no
choice over 459 sessions. Pupil diameter before the stimulus does not account
for the score of the midbrain reticular nucleus, in the 56 animals where it
could be tested; the pedunculopontine interval no longer excludes zero on the
8 animals left. The rule of the test is not robust to the loss of five animals
with both regions. The verdict of test 1 stays inconclusive.
