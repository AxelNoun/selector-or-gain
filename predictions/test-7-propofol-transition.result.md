# Test 7: transition under propofol, result on OpenNeuro ds006623

Date: 2026-12-30
Prediction file: `test-7-propofol-transition.md`, frozen by commit 360b2c8.
Commands: `python data/download_ds006623.py`, then
`python scripts/test7_huang.py`.
Data: Huang et al. 2026, doi:10.18112/openneuro.ds006623.v1.0.0, CC0. Of
1578 GB with the derivatives, 8.9 MB of tables are read; no image is.

## Outcome

Calibration, not discrimination: no verdict between A and B. What both models
must reproduce is in the data. The response is lost as propofol rises, it
returns as propofol washes out, and it returns at a lower modelled
concentration than the one at which it was lost, in every participant in whom
it returned.

The frozen file states what the models do: model A has the asymmetry and not
the loss, model B the loss and not the asymmetry, and the variant A-prime has
both. The data hold both, so neither model of record reproduces them, as the
frozen file had concluded from the simulations alone.

The second data set named in the frozen file, ds003171, is not analysed; the
reason is in the last section.

## What was measured

Set in decision 39 of `docs/decisions.md` before any concentration was read.
Response: the squeeze of the hand on instruction. Loss and return: the volumes
listed by the authors, the first instruction left without a squeeze and the
first squeeze after it. Dose: the effect-site concentration of propofol
computed from the Marsh model, at those volumes. Intervals: Student at 98.75%
on participants.

## Dose at loss and at return

26 participants lost the response. It returned before the end of the run in
20 of them.

| Concentration of the model | At loss (ug/ml) | At return (ug/ml) | Loss minus return | Interval | Positive |
| --- | --- | --- | --- | --- | --- |
| Effect site, 20 participants | 2.03 (s.d. 0.69) | 1.09 (s.d. 0.41) | 0.94 | 0.61 to 1.27 | 20 of 20 |
| Plasma, 20 participants | 2.12 (s.d. 0.72) | 1.02 (s.d. 0.35) | 1.10 | 0.75 to 1.46 | 20 of 20 |
| Effect site, target listed at loss | 1.70 | 1.09 | 0.61 | 0.33 to 0.89 | 19 of 20 |

The ratio of the mean doses at the effect site is 1.87. It is not to be set
beside the ratio of 1.70 of the switch of model A: one is a concentration and
the other a drive in mV, and the frozen file compares only the presence of an
asymmetry.

In the 6 participants whose response had not returned, the dose at return lies
below the concentration at the last volume of the run. Taking that
concentration in its place gives a lower bound of the difference: 0.94 ug/ml,
interval 0.62 to 1.25, positive in 25 of 26.

The third row was added after the first two had been read, for the reason
below, and is declared as such in decision 39.

## Found in the files

- The concentration of the series at the volume of the loss is above the
  target the authors list for the loss in 23 of 26 participants, and the series
  rise above the listed maintenance target (2.84 to 2.94 ug/ml against 2.4
  in the first six participants). The series and the table do not describe the same
  quantity; the descriptor does not say how the series were computed. The
  third row of the table uses the listed target instead: the difference is
  smaller and its interval still lies above zero.
- For one participant (sub-18) the table says that the infusion stopped at the
  start of the third run, and the series stays between 2.78 and 3.00 ug/ml
  through it. The response of this participant did not return. Their lower
  bound is the one negative difference; it is kept.
- Three pairs of participants have the same series in the second run to
  within 0.005 ug/ml. The concentrations are outputs of the model for the
  infusion given, not individual measurements.

## Limits

- No concentration was measured. Loss is read during a staircase of 0.4 ug/ml
  every five minutes and return during an unassisted washout, neither at
  equilibrium between plasma and brain. A model that misjudges that lag gives
  a difference between the two doses without any asymmetry in the brain. The
  data cannot separate the two, and the result is the presence of an
  asymmetry in modelled doses, no more.
- The times of loss and return are those of the authors and were not derived
  again from the force traces.
- The 6 participants without a return are not a random subset: they are those
  who took longest to respond again.
- ds003171 (17 volunteers, a story heard at four levels of sedation) holds
  images only: no dose, no response of the participant, no event. The measure
  of the frozen file cannot be computed on it. Whether the auditory response
  to the story is lost at deep sedation and back at recovery could be read
  from the images after a full preprocessing, which is not done here.
