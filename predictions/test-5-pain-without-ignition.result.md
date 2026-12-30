# Test 5: pain without ignition, result on CoSpine

Date: 2026-12-30
Prediction file: `test-5-pain-without-ignition.md`, frozen by commit 360b2c8.
Commands: `python data/download_ds005883.py`,
`python data/download_test5_atlases.py`, then
`python scripts/test5_cospine.py` (extra `imaging` of `pyproject.toml`).
A second alignment: `python scripts/test5_cospine_ants.py`.
Data: CoSpine, doi:10.18112/openneuro.ds005883.v1.1.1, CC0. Of 36.2 GB,
7.1 GB are read: the events, the anatomical image and the preprocessed
functional image of the brain of each of the 39 participants.

## Outcome

Exploratory, no verdict between A and B, as the frozen file sets. The test
does not separate the two readings. On participants held out, the activity of
the brainstem mask explains no variance of reported pain beyond the frontal
and insular cortex, and the cortex explains none beyond the brainstem: both
intervals contain zero. Neither interval is narrow enough to exclude a share
of a few percent on either side.

## What was measured

Set in decision 40 of `docs/decisions.md`: the statistic before any image was
analysed, the way the atlases are carried to each participant after the
alignment of one participant had been looked at and before any signal was
read, and the position of one image (below) before any statistic was computed.

Each participant received heat at one temperature of their own (42 to 50
degrees) fifteen times for 4 s and rated the intensity of each. "At equal
temperature" is therefore read within participants, across their fifteen
trials. The activity of a region at a trial is its response to that stimulus
in a regression of its mean signal. Ratings and activities are standardised
within each participant; a linear regression fitted on 38 participants
predicts the ratings of the one left out. The share of a set of regions beyond
another is the drop of squared error when it is added, over the variance of
the ratings of the participant left out. Intervals: Student at 98.75% on
participants.

Brainstem: the mask of the frozen file, carried from the template to each
participant; 44 to 106 voxels of 9 mm3, 64 on average. Cortex: middle frontal
gyrus and insular cortex of the Harvard-Oxford atlas.

## Variance of the ratings explained on the participant left out

39 participants, none left out.

| Share | Mean | Interval | Positive |
| --- | --- | --- | --- |
| Brainstem mask beyond the cortex | +0.002 | -0.0215 to +0.0255 | 18 of 39 |
| Cortex beyond the brainstem mask | +0.018 | -0.026 to +0.062 | 27 of 39 |
| Brainstem mask beyond the cortex, rank of the trial in every set | +0.003 | -0.022 to +0.027 | 19 of 39 |
| Cortex beyond the brainstem mask, rank of the trial in every set | +0.016 | -0.026 to +0.057 | 27 of 39 |

## Checks of the chain

Descriptions, not tests; they were declared before the signal was read.

| Region | Response to heat (%) | Interval | Correlation with the rating, within participants | Interval |
| --- | --- | --- | --- | --- |
| Brainstem mask | +0.196 | +0.094 to +0.298 | +0.123 | -0.006 to +0.252 |
| Insular cortex | +0.348 | +0.265 to +0.432 | +0.174 | +0.039 to +0.309 |
| Middle frontal gyrus | +0.044 | -0.062 to +0.151 | +0.037 | -0.100 to +0.174 |

The insular cortex responds to heat in 39 of 39 participants and the brainstem
mask in 33: the chain from the images to the activity of a trial detects the
stimulus. The middle frontal gyrus does not respond on average. The response
of the brainstem mask to heat says nothing between the models, as the frozen
file states: the brainstem relays nociception in both.

Alignment: the correlation between the anatomical image carried onto the
template and the template is 0.71 to 0.88 (mean 0.81); the rigid correction
between functional and anatomical image is 0 to 10.7 mm and 0.4 to 10.4
degrees. The alignment was run a second time for every participant: the mask
was looked at on the mean functional image, on three planes, and lies in the
midbrain tegmentum in each of the 39; the signal of the mask is identical to
that of the first run in each.

## A second alignment

Added on 2026-12-31, after the result above was known, to see whether it
depends on the alignment: `python scripts/test5_cospine_ants.py` carries the
mask of the frozen file and the two cortical regions with ANTs instead of
DIPY, and computes the same statistic. It runs in an environment of its own,
described in the header of the script.

| Alignment | Brainstem mask beyond the cortex | Interval | Cortex beyond the brainstem mask | Interval |
| --- | --- | --- | --- | --- |
| DIPY, of record | +0.002 | -0.0215 to +0.0255 | +0.018 | -0.026 to +0.062 |
| ANTs | -0.006 | -0.013 to +0.002 | +0.021 | -0.026 to +0.068 |

The reading is the same: no share on either side whose interval lies above
zero. The activity of the trials read with the two alignments correlates,
within participants, at 0.98 on average for the middle frontal gyrus, 0.96
for the insular cortex and 0.86 for the brainstem mask, where it falls to
0.41 in one participant. The signal of a mask of some seventy voxels depends
on where the alignment puts it; that of the cortical regions hardly does.

ANTs gives the same numbers twice only with its seed set and on one thread,
which the script does; the files of two such runs are identical for the 39
participants. In four earlier runs without these settings, which cannot be
repeated, the brainstem interval lay just below zero, its lower bound between
-0.0114 and -0.0087 and its upper bound between -0.0026 and -0.0002: adding
the brainstem to the cortex made the prediction slightly worse. In no run is
there a positive share.

## The nuclei one by one

As the frozen file asks. The share of each nucleus beyond the cortex, and of
the cortex beyond it; a nucleus counts in a participant from five voxels.

| Nucleus | Voxels (mean) | Participants | Nucleus beyond the cortex | Interval | Cortex beyond the nucleus | Interval |
| --- | --- | --- | --- | --- | --- | --- |
| Pedunculotegmental | 9.2 | 38 | -0.001 | -0.015 to +0.013 | +0.036 | -0.007 to +0.079 |
| Laterodorsal tegmental | 0.0 | 0 | not measured | | | |
| Midbrain reticular formation | 54.0 | 39 | +0.002 | -0.020 to +0.024 | +0.018 | -0.027 to +0.062 |
| Dorsal raphe | 21.8 | 39 | -0.005 | -0.013 to +0.004 | +0.025 | -0.025 to +0.076 |
| Locus coeruleus | 4.3 | 16 | -0.009 | -0.030 to +0.011 | +0.049 | -0.052 to +0.150 |
| Median raphe | 12.2 | 39 | -0.004 | -0.010 to +0.003 | +0.027 | -0.025 to +0.080 |
| Periaqueductal grey | 35.6 | 39 | -0.002 | -0.020 to +0.016 | +0.020 | -0.026 to +0.067 |
| Parabrachial complex | 1.4 | 4 | -0.045 | -0.1415 to +0.052 | +0.147 | -0.570 to +0.864 |
| Pontis oralis | 18.5 | 39 | -0.005 | -0.011 to +0.002 | +0.027 | -0.026 to +0.079 |
| Ventral tegmental area | 31.3 | 39 | -0.002 | -0.016 to +0.013 | +0.020 | -0.028 to +0.068 |

No interval excludes zero. The rows with the rank of the trial in every set
are in the output of the script and lead to the same reading.

## Found in the files

- The preprocessed functional image of sub-37 has lost its position in the
  scanner: its header holds a placeholder matrix where the 38 others hold that
  of the scanner. In those 38 the matrix is exactly that of the unprocessed
  image moved up by the slices dropped; the same rule gives the matrix of
  sub-37. No file is changed.
- In the deposit of the atlas, the file of the pedunculotegmental nucleus for
  both sides and the file named for its left side are the same file, with 92
  voxels on each side. It is read as the nucleus of both sides.
- The anatomical images hold the neck; an alignment started from the centres
  of mass misplaced the brainstem in the first participant tried, and was
  replaced before any signal was read (decision 40).

## Limits

- Power. With fifteen trials per participant and ratings that vary little
  (standard deviation 0.9 point on average, 0.4 at the least), the intervals
  are about 0.05 wide on the brainstem side and 0.09 on the cortical side. A
  share of two percent for either is as compatible with these data as none.
- Resolution. The slices are 4 mm thick and the mask is 64 voxels on average,
  mostly the midbrain reticular formation; the laterodorsal tegmental nucleus
  of the atlas is smaller than five voxels in every participant and does not
  enter alone. The signal of the mask is that of the midbrain tegmentum, not
  of a selector.
- The auxiliary assumption. Model A has no route from the selector to a
  report; "reported pain follows the selector" was added for this test. A null
  result on the brainstem side weighs on that assumption as much as on the
  model.
- The cortical side of the comparison rests on two regions chosen after the
  freeze and before the data, and one of them, the middle frontal gyrus, does
  not respond to the stimulus here.
- The alignment was checked by eye in every participant and against a
  second method. The two agree closely in the cortex and less in the
  brainstem, which is one more reason to read the brainstem side with care.
