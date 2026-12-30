# Test 6: response to cortical stimulation, result on DANDI 000458

Date: 2026-12-29
Prediction file: `test-6-cortical-stimulation.md`, frozen by commit 360b2c8.
Commands: `python data/download_dandi_000458.py`, then
`python scripts/test6_claar.py`.
Data: Claar et al. 2023, doi:10.48324/dandi.000458/0.230317.0039, CC-BY-4.0.
The 24 sessions are read over HTTP, 11.89 GB of 361.48 GB; no file is
downloaded whole.

## Outcome

Calibration, not discrimination: no verdict between A and B. The response the
models must reproduce is in the recordings. After a pulse in the deep layers,
the EEG of the awake mouse shows an early response and a later one; under
isoflurane the early response remains and the later one is reduced, in most
sessions below the threshold of a response.

The frozen file states what the models do with a brief pulse: model A gives no
late response to a pulse shorter than about 100 ms, model B gives one on 0.10
to 0.20 of trials. The pulse of the data is biphasic, 0.2 ms per phase. The
late response that model A is declared not to give is therefore found in the
recordings themselves, with the reservations of the last section.

## What was measured

Set in decision 37 of `docs/decisions.md`, before any EEG sample was read. For
each session, state and current: the EEG averaged over valid trials from -2 to
2 s around the pulse; the global field power, the standard deviation across
electrodes, in standard deviations of its values before the pulse; its mean in
three windows: 2 to 50 ms (early), 150 to 300 ms (where the article places the
rebound) and 200 to 500 ms (the late window of the frozen file). A response
counts as present above 3, the threshold of the article. Reference reading:
deep layers, highest current of the session. Intervals: Student on animal means
at 98.75%.

## Deep stimulation, highest current: 18 sessions, 17 animals

| Window | Sessions above 3, awake | Sessions above 3, isoflurane | Awake | Isoflurane | Awake minus isoflurane |
| --- | --- | --- | --- | --- | --- |
| 2 to 50 ms | 18 | 18 | 8.53 to 30.10 | 5.92 to 13.19 | 1.63 to 17.90 |
| 150 to 300 ms | 15 | 4 | 5.50 to 17.50 | 0.57 to 3.15 | 3.95 to 15.34 |
| 200 to 500 ms | 9 | 4 | 2.16 to 5.92 | 0.57 to 2.58 | 0.82 to 4.11 |

With the awake trials on which the animal is not running: 15 and 12 sessions
above 3 in the two later windows; awake minus isoflurane 4.87 to 17.36 and
0.94 to 4.83.

The early response is present in every session and in both states; it is
smaller under isoflurane. The later response is present awake and smaller
under isoflurane in both later windows. It is not abolished in every session:
4 of 18 stay above the threshold.

| Session | Target | Current (uA) | Trials awake / isoflurane | Electrodes | 2 to 50 ms, awake / isoflurane | 150 to 300 ms | 200 to 500 ms | Electrodes responding, 200 to 500 ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 546655_ses-20201023 | MOs | 90 | 119 / 75 | 22 | 16.68 / 19.25 | 6.99 / 3.43 | 2.53 / 1.23 | 6 / 2 |
| 551397_ses-20210211 | MOs | 50 | 120 / 120 | 27 | 53.34 / 17.23 | 21.81 / 2.63 | 6.52 / 1.31 | 20 / 13 |
| 551399_ses-20210128 | MOs | 80 | 120 / 120 | 22 | 7.89 / 3.49 | 4.72 / 0.28 | 1.47 / 0.39 | 7 / 0 |
| 569062_ses-20210218 | MOs | 60 | 120 / 120 | 28 | 37.03 / 15.52 | 25.66 / 0.81 | 9.75 / 0.26 | 21 / 0 |
| 569064_ses-20210408 | MOs | 60 | 120 / 119 | 30 | 49.84 / 16.63 | 32.11 / 3.07 | 9.06 / 3.30 | 23 / 1 |
| 569068_ses-20210304 | MOs | 40 | 120 / 118 | 30 | 28.65 / 14.09 | 14.62 / 2.28 | 3.73 / 2.27 | 30 / 6 |
| 569069_ses-20210312 | MOs | 70 | 118 / 119 | 22 | 14.68 / 9.22 | 13.54 / 5.71 | 5.92 / 4.07 | 20 / 2 |
| 569070_ses-20210401 | MOs | 60 | 109 / 120 | 26 | 11.47 / 6.28 | 10.70 / 0.36 | 3.19 / 0.32 | 9 / 0 |
| 569072_ses-20210422 | SSp | 70 | 120 / 120 | 21 | 4.46 / 3.43 | 3.46 / 1.42 | 1.56 / 0.81 | 3 / 1 |
| 569073_ses-20210415 | MOs | 70 | 113 / 120 | 27 | 26.66 / 13.48 | 13.49 / -0.36 | 2.68 / 0.86 | 6 / 0 |
| 569073_ses-20210416 | SSp | 100 | 118 / 120 | 18 | 3.57 / 3.04 | 1.81 / 1.74 | 0.95 / 1.39 | 0 / 5 |
| 571619_ses-20210319 | MOs | 60 | 120 / 120 | 24 | 37.91 / 12.99 | 19.46 / 1.20 | 6.84 / 3.34 | 10 / 3 |
| 571620_ses-20210513 | SSp | 100 | 120 / 120 | 17 | 7.15 / 7.08 | 5.20 / 0.51 | 2.49 / 0.47 | 16 / 0 |
| 586466_ses-20210729 | SSp | 60 | 120 / 119 | 17 | 10.42 / 6.66 | 13.43 / 6.39 | 5.68 / 4.87 | 15 / 5 |
| 586468_ses-20210819 | SSp | 45 | 120 / 120 | 28 | 7.38 / 3.51 | 2.40 / 0.19 | 0.96 / 0.17 | 8 / 0 |
| 590479_ses-20210921 | SSp | 80 | 120 / 120 | 18 | 8.90 / 3.56 | 5.89 / 0.13 | 2.92 / 0.12 | 5 / 0 |
| 590480_ses-20211111 | SSp | 70 | 119 / 120 | 26 | 9.00 / 8.61 | 6.21 / 1.88 | 3.29 / 1.59 | 25 / 17 |
| 599017_ses-20220210 | SSp | 70 | 119 / 120 | 21 | 8.44 / 6.58 | 1.66 / 0.58 | 0.96 / 1.11 | 0 / 0 |

The last column counts the electrodes whose root mean square over the window
exceeds three times their root mean square before the pulse. The other
currents and every session are in the output of the script.

## Superficial stimulation, highest current: 12 sessions, 12 animals

| Window | Sessions above 3, awake | Sessions above 3, isoflurane | Awake | Isoflurane | Awake minus isoflurane |
| --- | --- | --- | --- | --- | --- |
| 2 to 50 ms | 12 | 11 | 2.24 to 22.40 | 2.81 to 10.90 | -1.27 to 12.20 |
| 150 to 300 ms | 5 | 2 | -1.87 to 12.32 | -1.30 to 5.89 | -0.90 to 6.76 |
| 200 to 500 ms | 1 | 2 | -0.76 to 5.47 | -0.93 to 3.98 | -0.25 to 1.92 |

The late response is not found after superficial stimulation, as the article
reports.

## Choices made after the frozen file

All in decision 37. The frozen file fixes no rule for the data. The windows,
the statistic and the trials were set from the article before any file was
opened. The choice of sessions was changed once, after the tables of trials of
the first files had been read and before any EEG sample was: the six files
without Neuropixels data, picked first for their size, stimulate the
superficial layers. A trial is left out when the data set flags it invalid.
Two sessions have many such trials: 387 in 569070_ses-20210401 and 720 in
586468_ses-20210819.

## What this result does not show

It does not separate the models: both were declared to fail or to pass only in
outline before the data. It does not test the selector of model A. The model
is a macaque cortex driven by a current in picoamperes on one area; the data
are a mouse cortex driven by a pulse of 10 to 100 microamperes through an
electrode, and the measure is a field power on the skull, not the ignition of
areas. The article relates the late component to bursts of thalamic neurons;
neither model has that mechanism, and a late response that a model obtained
from a sustained input would not be this one. The frozen window, 200 to
500 ms, opens after the second peak the article places near 180 ms, which is
why fewer sessions pass the threshold there than from 150 to 300 ms.
