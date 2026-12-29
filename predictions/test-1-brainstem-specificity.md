# Test 1: specificity of the brainstem signal

Status: **frozen on 2026-12-29**, by the commit that adds this file; not modified afterwards.

Date written: 2026-12-27
Commit of the models used: 4a90388
Dataset: IBL Brain-Wide Map (public release) and Steinmetz et al. 2019, trials
with a single stimulus. Sessions not yet chosen; none has been opened.
Species: mouse

## Form of the test

Single stimulus, chosen by the author on 2026-12-27 after the two-stream form
was found not to separate the models on the published tasks (see "Why not two
streams"). The choice was made after seeing simulations and before any data.

## Measure

On trials with one stimulus, on the left or on the right, the side of the
stimulus decoded from midbrain and pontine units in a window that ends before
movement onset, separately for detected and for missed trials, on held-out
sessions.

## Prediction of model A

The brainstem signal carries the side of the stimulus on every trial, whether
the trial is detected or missed, and from the first 200 ms. Simulated in closed
loop, marking 60 pA, three seeds of 100 trials (20261227, 1 and 2), script
`test1_stimulus_unique.py [seed]`. The side counts as carried when the selector
rate, averaged 100 to 300 ms after onset, is higher for the stimulated stream.

| Other stream | Stimulated stream | Detected trials | Side carried, detected | Side carried, missed | Marking, stimulated / other |
| --- | --- | --- | --- | --- | --- |
| 0 pA | 118 pA | 0.10 to 0.13 | 1.00 | 1.00 | 34 to 35 pA / 0.1 pA |
| 0 pA | 122 pA | 0.48 to 0.57 | 1.00 | 1.00 | 44 pA / 0.1 pA |
| 0 pA | 125 pA | 0.79 to 0.83 | 1.00 | 1.00 | 49 to 50 pA / 0.1 pA |
| 0 pA | 250 pA | 1.00 | 1.00 | no missed trial | 60 pA / 0.0 pA |
| 130 pA | 134.9 pA | 0.89 to 0.93 | 1.00 | 1.00 | 48 to 49 pA / 8 pA |
| 135 pA | 137.9 pA | 0.86 to 0.89 | 1.00 | 1.00 | 46 pA / 12 pA |

The last two rows use the affine contrast-to-current map of decision 26 of
`docs/decisions.md` at 25% contrast. Its base is a nuisance parameter and is
not chosen (decision 31); the verdict of this test does not depend on it. The signal is graded: the marking sent
back grows with the strength of the stimulus, from 34 to 60 pA.

## Prediction of model B

The brainstem signal is a level common to both streams. It carries no side on
any trial: decoding of the side from brainstem units is at chance by
construction, while brainstem activity may still predict detection.

## Decision rule

The rule is that of decision 31 of `docs/decisions.md`, coded in
`src/selector_or_gain/analysis/verdict.py` (`presence_verdict`).

Confirmatory outcome: the side of the stimulus decoded on missed trials
(stimulus present, wheel not turned) of Steinmetz et al. 2019, from units of the
midbrain reticular nucleus, the only part of the tegmentum that data set
records, in the window from 0 to 200 ms after stimulus onset. Score: balanced accuracy of a cross-validated regularised logistic
regression minus the mean of its null distribution, one score per session,
averaged per animal. Positive control: the same score in primary visual cortex,
in the same animals. Intervals: Student, on animal means, two-sided at 98.75%
(decision 32).

| Tegmentum score | Tegmentum minus half of the control | Verdict |
| --- | --- | --- |
| interval above zero | interval not below zero | for A |
| interval not above zero | interval below zero | for B |
| interval above zero | interval below zero | inconclusive: present but weak |
| anything else | | inconclusive |

Inconclusive also when the control is not above zero, when fewer than three
animals have both regions, or when the tegmentum is not covered. The verdicts
at a share of 0.25 and 0.75 are reported beside the verdict of record.

Expected sensitivity, stated before the data: the published table of regions
gives at least five mice with both regions (decision 32). With five to seven
animals the rule can return "for A" (0.18 to 0.57 of synthetic cases at a noise
of half the control) and is unlikely to return "for B" (0.05 to 0.13). An
inconclusive result on this data set is therefore weak evidence either way.

Replication, not confirmatory: the same score on detected trials at matched
movement, in both data sets. The published articles already report stimulus
side or visual responses in the midbrain reticular nucleus (decision 31), so
this part is not blind.

## Controls

Movement: the midbrain also prepares the turn, and the turn follows the side.
Missed trials, with no turn, are the cleanest comparison and are the reason the
prediction is stated for them separately.

Sensory relay: this is the main weakness of the form. In the model the side is
also carried by V1 and by area 9/46d on every trial, so the test does not show
that the brainstem selects; it shows only that its signal is not a common level.
Visual structures of the midbrain, the superior colliculus first, carry the side
of a stimulus whatever the model. Units of the superior colliculus and of the
visual thalamus are therefore excluded, and a result for A in the remaining
tegmentum counts against B without establishing A's selector.

Arousal: pupil or running as covariate. Parameters: five free for A, three for
B, see `parameter-budget.md`.

## Why not two streams

A property of the models: with two streams and a small asymmetry near threshold,
A lets the stronger stream dominate where the cortex alone and B hesitate. Share
of trials in which the stronger stream dominates, five seeds of 100 trials,
script `fenetre_bruit.py [seed] [amplitude]`:

| Both streams | Supplement | Cortex alone | Model B | Model A |
| --- | --- | --- | --- | --- |
| 120 pA | 1 pA | 0.556 | 0.580 | 1.000 |
| 130 pA | 1 pA | 0.796 | 0.768 | 1.000 |
| 135 pA | 1 pA | 0.924 | 0.888 | 0.996 |
| 120 pA | 5 pA | 0.896 | 0.878 | 1.000 |

The published tasks do not sample that regime. The IBL task shows one stimulus
per trial (100, 25, 12.5, 6.25 or 0% contrast). The task of Steinmetz et al.
2019 shows two, but each side takes 0, 25, 50 or 100%, and under the affine map
fitted on its published misses the stronger stream dominates on at least 0.99 of
trials for the cortex alone, for B and for A, over three seeds and four values
of the free base (script `calibration_conditions.py`). The mice turn the wrong
way on 20.0% of such trials; none of the three reproduces it.

## Inclusion rules

No session list is frozen, because no data set has been opened. The rules that
produce the list are frozen instead, and the list will be their output, with the
number of sessions and animals removed by each rule (decision 33 of
`docs/decisions.md`). Every threshold is the one the source article states for
its own analyses. Two rules are specific to this test and are chosen here: a
stimulus on one side only, and the floor of 5 missed trials on each side.

Steinmetz et al. 2019, confirmatory outcome:

1. Sessions: those of the article, which keeps a session when at least 12 trials
   of each type can be analysed.
2. Trials: stimulus on one side only, no wheel movement of any kind from -50 to
   400 ms around stimulus onset, which is the article's definition of a trial
   without movement. Missed trials that follow two or more missed trials are
   dropped as disengaged, as in the article.
3. Units: those passing the article's criteria, in a region with at least 13
   such units in the session.
4. A session enters when it has at least 12 missed trials, the article's own
   minimum for a trial type, with at least 5 on each side, one per fold of the
   cross-validation, and both the midbrain reticular nucleus and primary visual
   cortex.
5. An animal enters when at least one of its sessions does. Fewer than three
   animals: inconclusive.

IBL Brain-Wide Map, replication on detected trials:

1. Sessions with at least 400 trials; trials with a first wheel-movement time
   between 0.08 and 2 s; regions with at least 5 well-isolated neurons in the
   session and 20 over all sessions. These are the criteria of the article.
2. Window from 0 to 125 ms after stimulus onset, on trials whose first movement
   comes at 125 ms or later, the bound Steinmetz et al. use to exclude turns
   made before the stimulus could be acted on. The same window and bound apply
   to the detected trials of Steinmetz et al.
3. Tested region: the midbrain reticular nucleus, common to both data sets. The
   pedunculopontine, laterodorsal tegmental, cuneiform and pontine reticular
   nuclei are reported one by one, without a verdict.

Decoder, in both, as in the IBL article: logistic regression with an L1
penalty, classes weighted by the inverse of their frequency, nested
cross-validation with five outer and five inner folds, ten runs with fixed
seeds, balanced accuracy averaged over runs. Null: 200 pseudo-sessions for the IBL task, whose
generative process is published; 200 permutations of the side within contrast
level for Steinmetz et al.

## What stays unknown until the data are opened

The number of sessions and animals the rules keep. The published table of
regions guarantees at least five animals with both regions (decision 32); how
many of their sessions have enough missed trials is not published.

It can be bounded from the figures the article prints: 9,538 trials over 39
sessions, and missed trials on 10.1% (s.d. 8.3) of high-contrast and 29.8%
(s.d. 19.8) of low-contrast single stimuli. With equally likely conditions,
which the article does not state (it weights easy trials more), and no
exclusion, a session has 8 to 11 missed single-stimulus trials on each side on
average, script `test1_rendement_attendu.py`. A minimum of 12 on each side,
the first rule written, would then keep 0.10 to 0.27 of sessions, about 1 to 3
of the 11 recordings of the midbrain reticular nucleus: too few for three
animals. The rule above keeps 0.58 to 0.79, about 6 to 9 of the 11. Both are
upper bounds. Rule 4 was changed for this reason, on 2026-12-29, from published
figures alone and before any data; the verdict under 12 on each side is
reported beside the verdict of record. If
the rules keep fewer than three animals the test is inconclusive, and that
outcome is reported as such, with the counts. The mouse counterpart of the
mesopontine tegmental anaesthesia area is not established: a verdict here
concerns the midbrain reticular nucleus, not that area.
