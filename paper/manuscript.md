# Selector or gain: testing two functional roles for the brainstem in conscious access with predictions frozen before the data

Axel Coiffard-Donaty

Affiliation and correspondence: to be completed by the author.

Draft of 2026-12-31. Not peer reviewed.

## Abstract

Two accounts give the brainstem different functional roles in conscious access.
In one, a node of the mesopontine tegmentum selects which stream of information
gains access to cortex-wide processing. In the other, the cortex selects by
ignition and the brainstem only supplies a global level of vigilance. We wrote
both as models that share one simulated cortex of 40 areas and differ only in
where selection takes place, and we committed their predictions for seven tests
before opening any data set. Two confirmatory tests on recordings of the mouse
midbrain are inconclusive: one keeps 2 animals where the rule requires 3, the
other has a positive control that is not detected. A third, on the anaesthetic
dose after a lesion of the mesopontine tegmental anaesthesia area in rats, is
for the selector model (bilateral lesion minus control, 3.8 to 17.8 mg/kg), on
values read from a published figure and with a sign known before the rule was
written. Four further tests return no verdict by design, and two of them show
responses that neither model reproduces. The data available today do not decide
between the two roles. The question is about a functional role only: nothing
here bears on subjective experience.

## Introduction

Devor and Baron (2026) propose that the brainstem does more than keep the
cortex awake: a node of the mesopontine tegmentum would choose, among the
streams the cortex evaluates, the one that gains access to cortex-wide
processing. Global workspace models hold instead that the cortex makes that
choice by itself, through ignition, and that ascending systems set a level of
vigilance (Dehaene and Changeux 2005; Klatzmann et al. 2025). The two accounts
are rarely confronted on the same data, in part because the first is verbal.

We formalise both and ask where they diverge. Model A is our formalisation of
the brainstem theory; it is not a model published by its authors. Model B is
the cortical model of Klatzmann et al. with its vigilance current assigned to
the brainstem, which is a simplification: Dehaene and Changeux relate vigilance
to nuclei of the brainstem, basal forebrain and hypothalamus, and Klatzmann et
al. assign the current to no structure.

The claim tested is functional: selector or gain. We make no claim about
subjective experience, and none of the measures below is a measure of it.

## Models

Both models use the same cortex: 40 areas, each with two excitatory populations
and one inhibitory population, written from the equations of Klatzmann et al.
(2025). The two excitatory populations carry two streams. Our implementation
reproduces ignition in association areas and a sigmoidal detection curve; its
detection rate levels off at 0.63, below the 80% the article reports for a
strong stimulus (Figure 1).

In model B the brainstem adds one constant current to both streams, on the 30
areas highest in the hierarchy. In model A a selector reads the cortical
current of each stream, a divisive competition between the streams returns one
weight per stream, and a marking current of the same amplitude, 60 pA, is
distributed by those weights on the same 30 areas. The form of the competition
is that of Mysore and Knudsen (2012) for the avian midbrain; its use for the
mammalian tegmentum is an assumption. A state switch, taken from Phillips and
Robinson (2007) as transcribed by Skeldon et al. (2014), gates the marking; it
has two stable states for a drive between 1.45 and 2.46 mV.

With one stimulated stream, the two models send different currents and produce
the same cortical response (Figure 2). They diverge on what the brainstem
carries, on lesions and on the transition between states, which is where the
tests are placed.

Model A has five free parameters and model B three. We did not trim model A to
equalise the counts, because three of its extra parameters are the claim under
test; the difference of two is reported here as it is.

## Predictions and decision rules

Seven prediction files were committed on 2026-12-29, before any data set was
opened, and have not been edited since. Each states what the two models
predict, the outcome measure, the inclusion rules and, for tests 1 to 3, the
rule that returns a verdict. Tests 4 to 7 return no verdict by design: test 4
because the two models agree, test 5 because it is exploratory, tests 6 and 7
because they are calibrations.

Model B predicts no effect in tests 1 and 2, and an absence cannot be shown by
a non-significant test (Altman and Bland 1995). The rule therefore compares
the effect in the tested region with one half of the same effect in a positive
control recorded in the same animals, and returns "inconclusive" when the
control itself is not detected. Where the models predict opposite signs, the
rule is the directional one of Jones and Tukey (2000). Intervals are Student
intervals at 98.75% on the independent unit (animal or participant); the level
was set by simulation so that the family-wise rate of a wrong verdict over the
three confirmatory tests stays under 0.05.

Choices the frozen files leave open are dated in `docs/decisions.md`; those
made after a result had been read are marked as such there and below.

## Results

### Test 1: does the tegmentum carry the side of a stimulus that is missed?

Model A predicts that the brainstem signal carries the side of the stimulus on
every trial, detected or missed; model B predicts none. In the recordings of
Steinmetz et al. (2019), 39 sessions from 10 animals, the frozen rules keep 2
sessions from 2 animals with both the midbrain reticular nucleus and primary
visual cortex. The rule requires 3 animals: the test is inconclusive. The
definition of a missed trial that the verdict uses was chosen after the trial
counts had been seen.

A replication that is not confirmatory and not blind was run on the IBL
Brain-Wide Map (459 sessions, 139 animals), on detected trials, since that data
set holds too few missed trials (901). From 0 to 125 ms and before the first
movement, the side of the stimulus is decoded from the midbrain reticular
nucleus in 88 sessions of 62 animals (score 0.055 to 0.107; primary visual
cortex in 22 animals, 0.006 to 0.121; Figure 3). A level common to both streams
does not give this. It is not shown to be a sensory signal either: on these
trials the side of the stimulus is the side of the coming movement.

### Test 2: does the tegmentum separate detected from missed trials before the frontal cortex?

Model A predicts a separation in the brainstem 40 to 90 ms before the frontal
cortex; model B predicts none in the brainstem. Three sessions from 3 animals
pass the rules. Between 0 and 125 ms, detected and missed trials are not told
apart in secondary motor cortex, the positive control (-0.254 to 0.327), nor in
the reticular nucleus (-0.134 to 0.127). The test has no sensitivity in the
window that is free of movement and is inconclusive at its first stage; the
order of latencies is not examined.

### Test 3: does a lesion of the switch raise or lower the anaesthetic dose?

The models predict opposite signs. In model A a lesion weakens one coupling of
the switch and the dose needed rises, to 300% of its intact value at 80%
lesion. In model B a lesion removes vigilance and the dose falls, to 78.4% for
a complete lesion (Figure 4). Minert and Devor (2016) give the pentobarbital
dose at loss of the righting reflex in rats: 19.5 mg/kg in 35 controls and
30.3 mg/kg in 17 rats with a bilateral lesion of the mesopontine tegmental
anaesthesia area. The interval of the difference is 3.8 to 17.8 mg/kg: for A.

Three reservations apply. The values were read by digitisation of the
published figure; the verdict holds if every reading is wrong by one pixel
against it (2.5 to 18.1) and not by four (-1.4 to 19.2). The test was not
blind: the sign was known from the abstract of the article before the rule was
written. The measured effect, a dose multiplied by 1.55, is smaller than the
one the switch gives. The result concerns the switch and counts against a
brainstem that only supplies arousal; it does not establish a selector.

### Test 4: order of recovery after anaesthesia

Neither model predicts that executive functions return after simple ones.
In the data of Mashour et al. (2021), 30 anaesthetised participants and 30
controls, accuracy on the executive test returns before accuracy on the two
simple tests (-0.75 h, -1.43 to -0.07, and -1.75 h, -2.43 to -1.07; Figure 5).
Accuracy on that test was hardly impaired to begin with (0.33 standard
deviations), so this says little about recovery; on speed, which was impaired,
no order is found (-0.60 h, -1.39 to 0.19, and -0.65 h, -1.56 to 0.26).

### Test 5: reported pain, brainstem and cortex

Model A lets a nociceptive input be selected without cortical ignition, so
that reported pain would follow the brainstem; model B has it follow frontal
and insular activity. In the CoSpine data (Wei et al. 2025), 39 participants
with 15 heat stimuli each, a tegmental mask adds nothing to the frontal and
insular cortex in predicting the ratings of a participant left out (0.002,
-0.0215 to 0.0255), and the cortex adds nothing to the mask (0.018, -0.026 to
0.062; Figure 6). A second alignment of the atlases gives the same reading
(-0.006, -0.013 to 0.002, and 0.021, -0.026 to 0.068). The chain does
detect the stimulus: the insula responds in 39 of 39 participants. The test is
exploratory and does not separate the models.

### Test 6: response to a cortical pulse

In the recordings of Claar et al. (2023), 18 sessions from 17 mice with deep
stimulation, the early response of the EEG is above threshold in 18 sessions
awake and 18 under isoflurane. The late response, 200 to 500 ms, is above
threshold in 9 sessions awake and 4 under isoflurane (awake minus isoflurane,
0.82 to 4.11; Figure 7). The prediction file had stated that model A gives no
late response to a pulse shorter than about 100 ms and that model B gives one
on 0.10 to 0.20 of trials. Neither reproduces the data.

### Test 7: loss and return of responsiveness under propofol

In the data of Huang et al. (2026), the response is lost at a modelled
effect-site concentration of 2.03 µg/ml and returns at 1.09 µg/ml in the 20
participants, of 26, in whom it returned: a difference of 0.94 µg/ml (0.61 to
1.27), positive in 20 of 20 (Figure 5). The prediction file had stated that
model A has the asymmetry (its switch turns off at 2.46 mV and back on at
1.45 mV) but not the loss, and model B the loss but not the asymmetry. Neither
model of record has both. A variant of model A in which the switch also
inhibits the cortex has both; it was declared after the simulations and before
the data, carries one more free parameter, and is not the model of record.

## Limits

- Species are mixed. The cortex is that of the macaque; the tests use mice,
  rats and humans. No test maps a model quantity to a measured one without an
  assumption, and tests 1 to 3 rely on signs and on a positive control for
  that reason.
- No open data set records the mesopontine tegmental anaesthesia area itself.
  Tests 1 and 2 use the midbrain reticular nucleus, the only part of the
  tegmentum their data set records; the mouse counterpart of that area is not
  established. Test 3 concerns the area, through values read from a
  figure. The values per animal were not available.
- The one verdict concerns the switch of model A, not its selector. No test
  here establishes selection of content by the brainstem.
- Tests 4, 6 and 7 are calibrations or agreements: they cannot favour a model,
  and tests 6 and 7 show that both models of record lack a property of the
  data.
- Test 5 has little power (15 trials per participant, ratings that vary
  little) and a resolution of 4 mm slices: its mask, 64 voxels on average, is
  the midbrain tegmentum, not a selector. It also rests on an assumption added
  for the test, that reported pain follows what is selected.
- Several analysis choices were made after the freeze. Each is dated in
  `docs/decisions.md`, and those made after a result was read are stated with
  the result.
- Model A has two more free parameters than model B. The comparison of
  predictive likelihood on held-out sessions, named in the parameter budget as
  the primary criterion, was not run on any data set above.
- The second data set named for test 7 (OpenNeuro ds003171) holds images only
  and was not analysed.

## Conclusion

Written as two models that share a cortex, the selector account and the gain
account make opposite predictions on a small number of measures. On the open
data we could find, two of the three confirmatory tests cannot decide, and the
third favours the selector model on its switch, with reservations that the
values per animal would lift. The comparison remains open. Two things
would move it: recordings of the tegmentum on missed trials in at least three
animals, and doses per animal after lesion.

## Code and data availability

Code, prediction files, result files and the command that produces each number
and each figure: https://github.com/AxelNoun/selector-or-gain (BSD 3-Clause).
No data set is redistributed; `data/README.md` gives the source, the licence
and the download command of each.

| Figure | Command |
| --- | --- |
| 1 | `python scripts/figure_detection_curve.py` |
| 2 | `python scripts/figure_predictions.py` |
| 3 | `python scripts/figure_tests_1_2.py` |
| 4 | `python scripts/figure_test_3.py` |
| 5 | `python scripts/figure_tests_4_7.py` |
| 6 | `python scripts/figure_test_5.py` |
| 7 | `python scripts/figure_test_6.py` |

Figure 1. Simulation. Detection curve of the shared cortex and mean rates in
V1 and area 9/46d on hits and misses.

Figure 2. Simulation. Current sent by the brainstem to each stream, and rates
in V1 and area 9/46d, under model A and model B, for one stimulated stream;
same axes for both models.

Figure 3. Data. Decoding scores per session for tests 1 and 2 (Steinmetz et
al. 2019) and per animal for the replication of test 1 (IBL), with 98.75%
intervals on animal means.

Figure 4. Left, data: pentobarbital dose per group, mean and standard error
read from Figure 4C of Minert and Devor (2016). Right, simulation: dose needed
against the extent of the lesion under each model, logarithmic axis.

Figure 5. Data. Test 4: mean time of return of accuracy on six tests, and
differences between executive and simple tests with 98.75% intervals. Test 7:
modelled effect-site concentration of propofol at loss and at return of the
response, one line per participant.

Figure 6. Data. Test 5: response to heat and correlation with the rating in
three regions, and share of the variance of the rating each side adds to the
other, with two alignments; 98.75% intervals over participants.

Figure 7. Data. Test 6: response of the EEG in three windows after a cortical
pulse, awake and under isoflurane; 98.75% intervals over animals.

## Tools and acknowledgements

To be written by the author.

## References

- Altman DG, Bland JM (1995). BMJ 311(7003): 485.
  doi:10.1136/bmj.311.7003.485
- Claar LD, Rembado I, Kuyat JR, Russo S, Marks LC, Olsen SR, Koch C (2023).
  Cortico-thalamo-cortical interactions modulate electrically evoked EEG
  responses in mice. eLife 12: RP84630. doi:10.7554/eLife.84630
- Dehaene S, Changeux JP (2005). Ongoing spontaneous activity controls access
  to consciousness: a neuronal model for inattentional blindness. PLoS Biol
  3(5): e141.
- Devor M, Baron M (2026). Brainstem theory of consciousness. The
  Neuroscientist. doi:10.1177/10738584261470362
- Huang Z, Tarnal V, Fotiadis P, Vlisides PE, Janke EL, Puglia M, McKinney AM,
  Jang H, Dai R, Picton P, Mashour GA, Hudetz AG (2026). An open fMRI resource
  for studying human brain function and covert consciousness under anesthesia.
  Sci Data 13: 127. doi:10.1038/s41597-025-06442-2
- International Brain Laboratory (2025). A brain-wide map of neural activity
  during complex behaviour. Nature 645: 177-191. doi:10.1038/s41586-025-09235-0
- Jones LV, Tukey JW (2000). Psychol Methods 5(4): 411-414.
  doi:10.1037/1082-989x.5.4.411
- Klatzmann U, Froudist-Walsh S, Bliss DP, Theodoni P, Mejías J, Niu M,
  Rapan L, Palomero-Gallagher N, Sergent C, Dehaene S, Wang XJ (2025). A
  dynamic bifurcation mechanism explains cortex-wide neural correlates of
  conscious access. Cell Rep 44(3): 115372. doi:10.1016/j.celrep.2025.115372
- Mashour GA, Palanca BJA, Basner M, Li D, Wang W, Blain-Moraes S, Lin N,
  Maier K, Muench M, Tarnal V, Vanini G, Ochroch EA, Hogg R, Schwartz M,
  Maybrier H, Hardie R, Janke E, Golmirzaie G, Picton P, McKinstry-Wu AR,
  Avidan MS, Kelz MB (2021). Recovery of consciousness and cognition after
  general anesthesia in humans. eLife 10: e59525. doi:10.7554/eLife.59525
- Minert A, Devor M (2016). Brainstem node for loss of consciousness due to
  GABA(A) receptor-active anesthetics. Exp Neurol 275(Pt 1): 38-45.
  doi:10.1016/j.expneurol.2015.10.001
- Mysore SP, Knudsen EI (2012). Neuron 73(1): 193-205.
- Phillips AJK, Robinson PA (2007). J Biol Rhythms 22(2): 167-179.
  doi:10.1177/0748730406297512
- Skeldon AC, Dijk DJ, Derks G (2014). PLoS ONE 9(8): e103877.
- Steinmetz NA, Zatka-Haas P, Carandini M, Harris KD (2019). Distributed coding
  of choice, action, and engagement across the mouse brain. Nature 576: 266-273.
  doi:10.1038/s41586-019-1787-x
- Wei Z, Lin X, Zhang L, Guo L, Liu J, Hu L, Liu Y, Kong Y (2025). CoSpine open
  access simultaneous cortico-spinal fMRI database of thermal pain and motor
  tasks. Sci Data 12: 1696. doi:10.1038/s41597-025-05982-x
