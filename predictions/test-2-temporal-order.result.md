# Test 2: temporal order, result on Steinmetz et al. 2019

Date: 2026-12-29
Prediction file: `test-2-temporal-order.md`, frozen by commit 360b2c8.
Commands: `python data/download_steinmetz.py`, then
`python scripts/test2_steinmetz.py [jobs]`.
Data: Steinmetz et al. 2019, doi:10.6084/m9.figshare.9974357.v3, CC BY 4.0.

## Verdict

Inconclusive at stage 1. Between 0 and 125 ms after stimulus onset, detected
and missed trials are not told apart in secondary motor cortex, the positive
control, so the test has no sensitivity in that window. Stage 2, the order of
latencies, is not run, as the frozen rule states.

The frozen file said in advance that an inconclusive result here is weak
evidence against A, because the window that is free of movement may end before
the separation appears.

## Sessions

A missed trial is still from -50 to 400 ms and has no registered response
(decision 35 of `docs/decisions.md`). Of the 39 sessions, 7 have 13 neurons in
both the midbrain reticular nucleus and secondary motor cortex; 3 of them, from
3 animals, have 12 detected and 12 missed trials.

## Scores, reading of record

Score: balanced accuracy of detected against missed trials minus the mean of
the permutation null, spike counts from 0 to 125 ms minus the rate of the
200 ms before the stimulus. "Baseline": the same score from those 200 ms alone.

| Session | Detected / missed | Reticular nucleus | its baseline | Motor cortex | its baseline |
| --- | --- | --- | --- | --- | --- |
| Muller 2017-01-07 | 78 / 17 | -0.033 | 0.212 | -0.011 | 0.072 |
| Richards 2017-10-31 | 43 / 18 | 0.015 | 0.097 | 0.099 | 0.268 |
| Tatum 2017-12-07 | 39 / 18 | 0.006 | 0.032 | 0.020 | -0.022 |

Intervals on animal means at 98.75%: reticular nucleus -0.134 to 0.127, motor
cortex -0.254 to 0.327, nucleus minus half of the control -0.102 to 0.058.

## Reported without a verdict

Stillness alone as the definition of a missed trial, 5 sessions, 4 animals:
reticular nucleus -0.108 to 0.154, motor cortex -0.086 to 0.070. The control is
not above zero under this reading either.

| Session | Detected / missed | Reticular nucleus | its baseline | Motor cortex | its baseline |
| --- | --- | --- | --- | --- | --- |
| Muller 2017-01-07 | 78 / 63 | 0.085 | 0.086 | -0.024 | 0.077 |
| Radnitz 2017-01-08 | 74 / 16 | -0.015 | -0.020 | 0.008 | -0.000 |
| Radnitz 2017-01-09 | 45 / 19 | 0.088 | 0.183 | -0.024 | 0.024 |
| Richards 2017-10-31 | 43 / 38 | -0.005 | 0.039 | 0.033 | 0.166 |
| Tatum 2017-12-07 | 39 / 29 | -0.024 | 0.063 | -0.033 | 0.005 |

Second reading announced in the frozen file: the window of a detected trial
runs to 25 ms before its movement onset, and a missed trial takes the window of
a detected trial of the same session drawn with a fixed seed.

| Session | Reading of a missed trial | Reticular nucleus | Motor cortex |
| --- | --- | --- | --- |
| Muller 2017-01-07 | record | 0.182 | 0.046 |
| Richards 2017-10-31 | record | 0.085 | 0.290 |
| Tatum 2017-12-07 | record | 0.019 | 0.111 |
| Muller 2017-01-07 | stillness alone | 0.234 | 0.053 |
| Radnitz 2017-01-08 | stillness alone | 0.036 | 0.165 |
| Radnitz 2017-01-09 | stillness alone | 0.196 | 0.106 |
| Richards 2017-10-31 | stillness alone | -0.010 | 0.242 |
| Tatum 2017-12-07 | stillness alone | 0.097 | 0.073 |

No interval was computed on this reading. Its details were coded after the
scores of the first reading had been read.

The baseline alone separates the trials in some sessions (up to 0.268), in the
direction Steinmetz et al. report for activity before the stimulus. By the
frozen control this is not a result for A.

Arousal as a covariate (`python scripts/arousal_steinmetz.py [jobs]`): mean
pupil area over the 200 ms before the stimulus, regressed out of the spike
counts inside each training fold. "Pupil": area under the ROC curve of pupil
area alone for the decoded label, 0.5 meaning no relation.

| Session | Reading of a missed trial | Pupil | Reticular nucleus | Motor cortex |
| --- | --- | --- | --- | --- |
| Muller 2017-01-07 | record | 0.509 | -0.029 | -0.034 |
| Richards 2017-10-31 | record | 0.722 | 0.039 | 0.053 |
| Tatum 2017-12-07 | record | 0.427 | 0.015 | -0.015 |
| Muller 2017-01-07 | stillness alone | 0.391 | 0.070 | 0.005 |
| Radnitz 2017-01-08 | stillness alone | 0.473 | -0.008 | 0.009 |
| Radnitz 2017-01-09 | stillness alone | 0.577 | 0.108 | -0.031 |
| Richards 2017-10-31 | stillness alone | 0.603 | 0.014 | 0.032 |
| Tatum 2017-12-07 | stillness alone | 0.483 | -0.031 | 0.003 |

The scores stay near zero with the covariate, as without it. No interval was
computed.

## Choices not fixed by the frozen file

Listed in decision 35: those of test 1, and labels permuted within stimulus
condition (side and contrast) for the null. The arousal covariate was coded
after the scores above had been read.

## What this result does not show

It does not show that the brainstem is silent about detection: the control
region is silent too in this window. It says that this data set, read before
movement, cannot order the brainstem and the frontal cortex.
