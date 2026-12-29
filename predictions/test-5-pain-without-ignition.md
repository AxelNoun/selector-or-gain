# Test 5: pain without ignition

Status: **frozen on 2026-12-29**, by the commit that adds this file; not modified afterwards.
Exploratory test, to be reported as such.

Date written: 2026-12-27
Commit of the models used: 4a90388
Dataset: CoSpine, OpenNeuro ds005883 (39 adults, thermal pain, simultaneous fMRI
of brain, brainstem and cervical cord). Not opened.
Species: human

## Measure

At equal stimulus temperature, the share of the variance of reported pain
explained by brainstem activity and by frontal and insular activity.

## Prediction of model A

A nociceptive input is selected and marked without any cortical ignition, and
the brainstem signal is graded with its intensity. The input reaches the
selector directly (decision 23 of `docs/decisions.md`). Simulated with the
cortex otherwise at rest, 50 trials, script `test5_douleur.py`:

| Direct input | Selector rate | Marking sent | Area 9/46d | Ignited trials |
| --- | --- | --- | --- | --- |
| 0 pA | 0.09 Hz | 0.0 pA | 0.03 Hz | 0.00 |
| 100 pA | 1.73 Hz | 0.8 pA | 0.03 Hz | 0.00 |
| 150 pA | 4.83 Hz | 57.1 pA | 0.28 Hz | 0.00 |
| 200 pA | 10.00 Hz | 60.0 pA | 0.29 Hz | 0.00 |
| 300 pA | 22.94 Hz | 60.0 pA | 0.30 Hz | 0.00 |
| 500 pA | 49.92 Hz | 60.0 pA | 0.30 Hz | 0.00 |

The brainstem rate rises fiftyfold from 100 to 500 pA while the frontal rate
stays at 0.3 Hz and no trial ignites. Reported pain, if it follows what is
selected, follows the brainstem and not the frontal cortex.

## Prediction of model B

The same intensity entering through the somatosensory cortex (area 3) ignites
the cortex in all or none: area 9/46d sits at 0.23 Hz at 0 and 100 pA and at
31.7 to 32.1 Hz from 150 to 500 pA, with 1.00 of trials ignited. The brainstem
signal is a constant. Reported pain follows frontal and insular activity, as a
step rather than a grade.

## What is reported

No verdict: the test is exploratory (decision 31 of `docs/decisions.md`). The
quantity reported is the variance of reported pain explained on held-out
subjects by brainstem activity beyond frontal and insular activity, and the
reverse, each with its Student interval over subjects at 98.75%. A larger share
for the brainstem points to A, the reverse to B; neither is called a result for
a model.

## Controls

The spinal cord and the brainstem relay nociception in any model, so a
correlation between brainstem activity and stimulus temperature says nothing;
the test is on reported pain at equal temperature. fMRI cannot resolve the
selector from neighbouring nuclei. Repeated on seeds 1 and 2 with the same
outcome: no ignited trial under A, selector rate within 0.2 Hz of the table.

## Declared before the data

1. The gain from stimulus temperature to input current is a parameter of this
   test alone, for both models: `parameter-budget.md` counts it apart, six
   against four.
2. Model A has no route by which a marked content is reported while the cortex
   does not ignite. "Reported pain follows the selector" is an auxiliary
   assumption added for this test. It is not an output of the model, and a
   result against A here can be laid on the assumption as well as on the model.
   This is why the test is exploratory.
3. Brainstem mask: the union of the pedunculotegmental nucleus, the laterodorsal
   tegmental nucleus and the midbrain reticular formation in version 2.0 of the
   Harvard Ascending Arousal Network Atlas (Edlow et al. 2024,
   doi:10.1126/scitranslmed.adj4303; atlas at doi:10.5061/dryad.zw3r228d2). The
   other brainstem nuclei of the atlas are reported one by one.
