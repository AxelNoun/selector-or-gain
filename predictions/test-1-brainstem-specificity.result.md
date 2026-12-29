# Test 1: specificity of the brainstem signal, result on Steinmetz et al. 2019

Date: 2026-12-29
Prediction file: `test-1-brainstem-specificity.md`, frozen by commit 360b2c8.
Commands: `python data/download_steinmetz.py`, then
`python scripts/steinmetz_inclusion.py` and `python scripts/test1_steinmetz.py [jobs]`.
Data: Steinmetz et al. 2019, doi:10.6084/m9.figshare.9974357.v3, CC BY 4.0.
The IBL replication is not run yet.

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
