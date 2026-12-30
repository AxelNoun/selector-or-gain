# Test 4: order of recovery, result on Mashour et al. (2021)

Date: 2026-12-30
Prediction file: `test-4-recovery-order.md`, frozen by commit 360b2c8.
Commands: `python data/download_mashour_2021.py`, then
`python scripts/test4_mashour.py`.
Data: source data of Figures 2 and 3 of Mashour et al. 2021,
doi:10.7554/eLife.59525, CC BY 4.0; 34 kB.

## Outcome

No verdict between A and B: the frozen file states that the two models agree
here. Executive function does not return after the simple functions. On
accuracy it returns before them; on speed no order is found. This is the
result the frozen file calls compatible with both models, and it is the one
the article reports.

The result on accuracy is weaker than its interval suggests, for a reason
given below: accuracy on the executive test was hardly impaired at all.

## What was measured

Set in decision 38 of `docs/decisions.md` after the article had been read and
before any time course was. 30 anaesthetised participants and 30 controls,
six tests, seven sessions from 0 to 3 h after the return of consciousness, no
missing cell. Deficit: the change of a participant from baseline minus the
mean change of the controls at the same session, in the standard deviations
of the authors. Time of return: the first session at which the deficit is
zero or above; a participant not back at 3 h enters at 3.5 h. Executive
function: Abstract Matching (AM). Simple functions: Motor Praxis (MP) and the
Psychomotor Vigilance Test (PVT). Intervals: Student at 98.75% on the
differences within participants.

## Time of return, AM minus each simple test

| Measure | Difference | Mean (h) | Student interval | Bootstrap of both groups | AM earlier / same session / later | Sign test |
| --- | --- | --- | --- | --- | --- | --- |
| Accuracy | AM minus MP | -0.75 | -1.43 to -0.07 | -1.53 to 0.58 | 22 / 2 / 6 | p = 0.0037 |
| Accuracy | AM minus PVT | -1.75 | -2.43 to -1.07 | -2.55 to -0.35 | 25 / 4 / 1 | p = 8e-07 |
| Speed | AM minus MP | -0.60 | -1.39 to 0.19 | -1.65 to 0.42 | 13 / 9 / 8 | p = 0.38 |
| Speed | AM minus PVT | -0.65 | -1.56 to 0.26 | -1.75 to 0.30 | 15 / 7 / 8 | p = 0.21 |

No interval lies above zero, which is what a return of executive function
after the simple ones would have required. On accuracy both Student intervals
lie below zero.

The bootstrap was added after these intervals had been read and is declared
as such in decision 38. The Student interval treats the learning read on the
controls as known; drawing both groups again, 10,000 times, carries its
uncertainty. With it AM still returns before PVT on accuracy, and the
interval of AM minus MP contains zero.

The Fractal 2-Back, reported beside AM without the same status, shows no
order against either simple test: its four Student intervals contain zero
(accuracy: -0.22 to 1.58 against MP, -1.01 to 0.37 against PVT; speed: -0.85
to 0.42 and -1.13 to 0.59).

## The six tests

Mean deficit of the anaesthetised group at the return of consciousness and at
3 h, mean and median time of return, and participants not back at 3 h, of 30.

| Measure | Test | Deficit at 0 h | Deficit at 3 h | Mean return (h) | Median (h) | Not back |
| --- | --- | --- | --- | --- | --- | --- |
| Accuracy | MP | -1.71 | -0.03 | 1.45 | 1.00 | 6 |
| Accuracy | VOLT | -2.63 | -0.72 | 2.13 | 2.00 | 10 |
| Accuracy | NBCK | -1.67 | -0.09 | 2.13 | 2.50 | 9 |
| Accuracy | AM | -0.33 | -0.39 | 0.70 | 0.50 | 2 |
| Accuracy | PVT | -14.86 | -0.65 | 2.45 | 2.50 | 10 |
| Accuracy | DSST | -13.31 | -0.61 | 2.32 | 2.75 | 13 |
| Speed | MP | -10.91 | -0.04 | 2.87 | 3.25 | 15 |
| Speed | VOLT | -4.87 | -0.66 | 2.10 | 2.50 | 13 |
| Speed | NBCK | -3.18 | -1.05 | 2.65 | 3.50 | 19 |
| Speed | AM | -5.85 | -0.22 | 2.27 | 3.00 | 12 |
| Speed | PVT | -6.25 | -0.61 | 2.92 | 3.50 | 19 |
| Speed | DSST | -8.76 | -0.41 | 2.90 | 3.50 | 20 |

## Against the article

The article concludes that executive function was not the last to return and
that AM was among the least impaired tests at the return of consciousness.
Both are found here. Its probabilities come from a non-linear mixed model that
is not refitted here, so they are quoted, not reproduced: on accuracy, a
probability of 65% that AM returned more than 30 minutes before MP; on speed,
68% that it did so before PVT.

## Limits

- Accuracy on AM starts 0.33 standard deviations below the controls and is
  0.39 below at 3 h. A deficit that small is crossed by chance at the first
  sessions, so the early return of AM on accuracy says that the test was
  hardly impaired, not that an impaired function recovered fast. The rule set
  in advance does not separate the two. Speed on AM was impaired (5.85
  standard deviations) and there the order is not established.
- Between a third and two thirds of the participants are not back at 3 h on
  speed. Their time is a lower bound, which pulls every difference on speed
  towards zero.
- A first session at or above the controls can be reached by chance and lost
  at the next one. No reading that requires the return to last was set in
  advance, and none was added.
- The tests are scored in the standard deviations of the authors, whose
  reference is not in the source data. Deficits of 13 and 15 standard
  deviations on accuracy (DSST, PVT) are taken as published.
- The link from a test to areas of the cortex is an interpretation, as the
  frozen file says. The models predict an order over areas of the macaque
  cortex; the data give an order over tests in humans.
