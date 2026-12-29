# Test 6: response to cortical stimulation

Status: **frozen on 2026-12-29**, by the commit that adds this file; not modified afterwards.
Calibration test: both models must pass it.

Date written: 2026-12-27
Commit of the models used: 4a90388
Dataset: DANDI 000458 (Claar et al. 2023, mouse, EEG and Neuropixels during
electrical stimulation of the cortex, awake then under isoflurane). Not opened.
Species: mouse

## Measure

The response to a brief cortical stimulation: an early local component and a
late widespread one, awake and under isoflurane.

## What both models must reproduce

A late, widespread response when awake, and its disappearance under isoflurane
with the early response preserved.

## What the models do

Neither reproduces the late response. A 20 ms pulse on both populations of one
area, 50 trials, script `test6_stimulation.py`; the late window runs from 200
to 500 ms after the pulse:

| Area, pulse | Condition | Early rate in the area | Other areas above 5 Hz, late | Ignited trials |
| --- | --- | --- | --- | --- |
| V1, 2000 pA | A awake | 61.2 Hz | 0 | 0.00 |
| V1, 2000 pA | A, switch off | 61.3 Hz | 0 | 0.00 |
| V1, 2000 pA | B awake | 61.0 Hz | 1 (11 and 16 on two other seeds) | 0.10 (0.16, 0.20) |
| V1, 2000 pA | B, GABA_A x 1.2 | 59.5 Hz | 0 | 0.00 |
| V1, 2000 pA | B, GABA_A x 1.5 | 57.9 Hz | 0 | 0.00 |
| F1, 2000 pA | A awake | 63.7 Hz | 0 | 0.00 |
| F1, 2000 pA | B awake | 65.8 Hz | 0 | 0.00 |

The early response is there and survives the anaesthetic in both models. The
late response is absent in model A, awake or not, on three seeds. Model B shows
part of it: 0.10 to 0.20 of trials ignite after a pulse in V1 over three seeds,
none after a pulse in F1, and the GABA_A factor removes it on every seed. At
500 pA the pattern is the same (0.08 of trials for B awake on the first seed,
0.00 elsewhere).

### Why model A has no late response: the pulse is too short

The absence is a matter of duration, not of a missing pathway. Pulse on V1,
awake, late window from 200 to 500 ms after the end of the pulse, share of
ignited trials on three seeds of 50 trials (script `test6_duree.py [seed]`):

| Pulse | Model | 20 ms | 50 ms | 100 ms | 200 ms | 500 ms |
| --- | --- | --- | --- | --- | --- | --- |
| 500 pA | A | 0.00 | 0.00 | 0.00 to 0.04 | 0.52 to 0.68 | 0.98 to 1.00 |
| 500 pA | B | 0.04 to 0.08 | 0.22 to 0.24 | 0.22 to 0.36 | 0.82 to 0.90 | 1.00 |
| 2000 pA | A | 0.00 | 0.00 | 0.00 | 0.06 to 0.12 | 0.90 to 0.98 |
| 2000 pA | B | 0.10 to 0.20 | 0.10 to 0.22 | 0.22 to 0.30 | 0.80 to 0.96 | 1.00 |

Model A ignites after a pulse of 200 ms or more and never after 100 ms or less.
The selector does engage on the shortest pulse: the marking reaches 55 to 60 pA
in every condition. It arrives too late to carry a 20 ms input to ignition,
whereas the vigilance current of model B is already in place when the pulse
comes. The difference between the models on this test is therefore the time the
closed loop of A needs, and it is a prediction of A that can be checked: no late
response to a stimulation shorter than about 100 ms.

## Decision rule

Calibration, not discrimination. As they stand, model A fails it and model B
passes it only in outline. This is reported as a limit of the models: the
cortex of Klatzmann et al. ignites on a sustained input of about 122 pA and a
20 ms pulse does not provide it.

Variant A-prime (decisions 29 and 30 of `docs/decisions.md`) does not change
this. Its awake state is that of model A, to the bit (same parameters, same
trajectory under the same seed). On its sleep branch a 20 ms pulse of 500 or
2000 pA on V1 ignites no trial, for a factor of 1.2 or 1.5 and on three seeds.

## Controls

The model is a macaque cortex and the data are from the mouse. A longer or
repeated pulse was not tried, so as not to tune the stimulus until the response
appears. Three seeds of 50 trials (20261227, 1 and 2); the table gives the first.
