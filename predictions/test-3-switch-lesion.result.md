# Test 3: switch and lesion, result

Date: 2026-12-29
Prediction file: `test-3-switch-lesion.md`, frozen by commit 360b2c8.
Command: `python scripts/test3_minert_devor.py`
Source: Minert and Devor 2016, doi:10.1016/j.expneurol.2015.10.001, accepted
manuscript, Figure 4C.

## Verdict

For A: a bilateral lesion of the mesopontine tegmental anaesthesia area raises
the pentobarbital dose at loss of the righting reflex. Model B predicted a lower
dose. The test was not blind (see the prediction file): its sign was known from
the abstract of the article before the rule was written.

## Data

The article gives the doses of lesioned rats in a figure only, so the frozen
rule applies in its form 3, then 2: values read once by digitisation, then the
interval on the difference of two group means without assuming equal variances.

| Group | Rats | Dose, mg/kg | Standard error |
| --- | --- | --- | --- |
| Control | 35 | 19.5 | 0.9 |
| Partial lesion | 12 | 23.4 | 1.9 |
| Bilateral lesion | 17 | 30.3 | 2.4 |

The image embedded in the manuscript has 1198 by 404 pixels, 0.24 mg/kg per
pixel. The eight axis ticks fit a line with a residual of at most 0.05 mg/kg.
The edges of the bars are blurred, and the standard errors were read on the
generous side.

## Interval

Bilateral lesion minus control, two-sided at 98.75%:

| Reading | Interval, mg/kg | Verdict |
| --- | --- | --- |
| As read | 3.8 to 17.8 | for A |
| Both means moved against the sign and both standard errors enlarged, one pixel | 2.5 to 18.1 | for A |
| The same, four pixels | -1.4 to 19.2 | inconclusive |

The verdict holds for a reading error of one pixel on all four quantities at
once and not for four. The values per animal would settle the matter; they are
not published.

## Reported without a verdict

- Partial lesion minus control: -2.0 to 9.8 mg/kg, which contains zero.
- Size of the effect: the dose is multiplied by 1.55. The switch of model A
  gives 3.0 at 80% lesion. The two "doses" are not the same quantity and only
  the sign was predicted, but the measured effect is smaller than the model's.
- The article reports that the dose rises with the share of the area that is
  lesioned (its Figure 4A, r squared 0.37, 55 rats), in the direction A predicts.
  That figure was not digitised.

## What this result does not show

It concerns the switch, not the selection of content. It counts against a
brainstem that only supplies arousal, as model B has it; it does not establish
the selector of model A.
