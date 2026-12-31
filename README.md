# selector-or-gain

[![CI](https://github.com/AxelNoun/selector-or-gain/actions/workflows/ci.yml/badge.svg)](https://github.com/AxelNoun/selector-or-gain/actions/workflows/ci.yml)
[![License: BSD 3-Clause](https://img.shields.io/badge/license-BSD--3--Clause-blue.svg)](LICENSE)

Selector or gain: two functional roles for the brainstem in conscious access,
written as two models, with predictions frozen before the data were opened.

## Question

Does the brainstem select which stream of information gains access to
cortex-wide processing, or does it only set a global level of vigilance for a
cortex that selects on its own?

Two models share the same simulated cortex and differ only in where selection
takes place:

| | Model A: selector | Model B: gain |
| --- | --- | --- |
| Where selection takes place | a selector in the mesopontine tegmentum reads the cortex and marks one stream | the cortex selects through ignition |
| What the brainstem contributes | the selection, and a state switch | a single vigilance current |
| Source | this project's formalisation of the brainstem theory of Devor and Baron (2026) | Dehaene and Changeux (2005), Klatzmann et al. (2025) |

Dehaene and Changeux relate vigilance to ascending systems of the brainstem,
basal forebrain and hypothalamus. Klatzmann et al. include a vigilance current
without assigning it to any structure, so its attribution to the brainstem
alone is a simplification made here.

The project tests a functional role (selector or gain). It makes no claim
about subjective experience.

## How to read this repository

Each test has a file in [predictions/](predictions/) that states what model A
and model B predict, the outcome measure, the inclusion rules and the rule that
returns a verdict. The seven files were committed on 2026-12-29, before any
data set was opened, and are not edited afterwards. A result is a separate
`.result.md` file beside its prediction, with the command that produces every
number in it. Choices the frozen files leave open are dated and justified in
[docs/decisions.md](docs/decisions.md); those made after a result had been read
are marked as such. A result that is unfavourable to a model, or inconclusive,
is reported as it is.

| Path | Content |
| --- | --- |
| `src/selector_or_gain/cortex/` | the cortical model shared by A and B |
| `src/selector_or_gain/brainstem/` | vigilance current of B; selector and switch of A |
| `src/selector_or_gain/tasks/` | simulated tasks |
| `src/selector_or_gain/analysis/` | decoding, inclusion rules and verdict rules |
| `scripts/` | one script per figure or test |
| `tests/` | unit tests and regression tests |
| `predictions/` | frozen predictions and their results |
| `data/` | download scripts and checksums; no data file is tracked |
| `docs/model.md` | equations, parameters and their sources |
| `docs/decisions.md` | dated modelling and analysis choices |
| `paper/` | draft of the manuscript, and every number in it with its source |

## Status

Model B is implemented: a 40-area cortex written from the equations of Klatzmann et
al. (2025), a vigilance current and a detection task. It reproduces ignition in
association areas, the return of V1 to baseline and a sigmoidal detection curve. The
detection rate levels off at 0.63, below the 80% reported for a strong stimulus.
Deviations from the article are listed in [docs/decisions.md](docs/decisions.md);
equations and parameter sources are in [docs/model.md](docs/model.md).

Model A is implemented in `src/selector_or_gain/brainstem/`: a competitive selector
that reads the cortex and marks one stream, and a state switch. Its equations and
parameter sources are in [docs/model.md](docs/model.md).

Results so far: two confirmatory tests are inconclusive and one is for A, on
values read from a published figure.

| Test | Data | Result |
| --- | --- | --- |
| 1, side of the stimulus in the brainstem on missed trials | Steinmetz et al. 2019 | inconclusive: 2 animals, 3 required |
| 1, replication on detected trials, not confirmatory | IBL Brain-Wide Map | side of the stimulus read from the midbrain reticular nucleus in 62 animals; no verdict |
| 2, detected against missed trials before movement | Steinmetz et al. 2019 | inconclusive: the positive control is not detected |
| 3, lesion of the switch and anaesthetic dose | Minert and Devor 2016, Figure 4C | for A, on values read from a figure |
| 4, order of recovery after anaesthesia, no verdict by design | Mashour et al. 2021 | executive function does not return after the simple functions, which both models allow |
| 5, reported pain against brainstem and cortical activity, exploratory | CoSpine, OpenNeuro ds005883 | on participants held out, neither the brainstem mask nor the frontal and insular cortex explains variance of the ratings beyond the other; both intervals contain zero; no verdict |
| 7, transition under propofol, calibration | Huang et al. 2026, OpenNeuro ds006623 | the response returns at a lower modelled dose than the one at which it was lost, in 20 of 20 participants; neither model of record has both the loss and the asymmetry; no verdict |
| 6, response to cortical stimulation, calibration | Claar et al. 2023, DANDI 000458 | the late response is in the data, awake and reduced under isoflurane; neither model reproduces it; no verdict |

## Installation

Python 3.12 or later. Dependencies are pinned in `pyproject.toml`.

```
python -m pip install -e ".[dev]"
```

## Reproducing the figures

Two input files cannot be redistributed. [data/README.md](data/README.md) explains
how to obtain them and build the connectivity matrices. Then:

```
python scripts/figure_detection_curve.py
```

writes the detection curve to `results/` (1 to 2 minutes with four processes).
`python scripts/sensitivity_detection.py` regenerates the rates quoted in
`docs/decisions.md`. `python scripts/detection_code_settings.py VARIANT.npz`
regenerates the comparison with the settings of the authors' code quoted there
(about 3 minutes with six processes); its header gives the command that builds
the connectivity variant.

The other figures of the manuscript are drawn from the output of the tests. Each
script below reads files of `results/` that its header names with the command
that writes them: a test is run with its output kept, for example
`python scripts/test4_mashour.py > results/test4_mashour.txt`.

```
python -m pip install -e ".[figures]"
python scripts/figure_predictions.py
python scripts/figure_tests_1_2.py
python scripts/figure_test_3.py
python scripts/figure_tests_4_7.py
python scripts/figure_test_5.py
python scripts/figure_test_6.py
```

Each writes a PDF and a PNG to `results/`. `figure_predictions.py` is a simulation
and needs the connectivity matrices only (about 20 seconds); the others take a few
seconds.

```
python -m pip install -e ".[video]"
python scripts/video_gate.py
```

writes to `results/` a video of 44 seconds and a page with a timeline that opens in
a browser without anything installed: two competing streams under each model, on one
clock and one scale (simulation; about 15 minutes, most of it spent drawing the 1320
frames). The diagram is drawn by [neurovisnn](https://github.com/AxelNoun/neurovisnn)
in the notation of Senk et al. (2022).

```
python scripts/preparation/lesion_b.py > results/preparation/lesion_b.txt
python scripts/page_lesions.py
```

writes `results/page_lesions.html`, a page with two sliders, the extent of the
lesion and the dose: the dose at which each model loses its response, as in the
simulation panel of the figure of test 3. The two doses are not the same quantity;
each is relative to the intact brainstem of its own model.

## Reproducing the tests

```
python data/download_steinmetz.py
python scripts/steinmetz_inclusion.py
python scripts/test1_steinmetz.py 8
python scripts/test2_steinmetz.py 8
python scripts/arousal_steinmetz.py 8
python scripts/test3_minert_devor.py
```

The download is 8.86 GB (16.5 GB unpacked). The argument is the number of
processes; with 11, tests 1 and 2 took about one hour each. The scores do not
depend on it. Test 3 needs no data file.

```
python data/download_ibl.py
python scripts/ibl_inclusion.py
python scripts/test1_ibl.py 8
python data/download_ibl_pupil.py
python scripts/arousal_ibl.py 8
python data/download_dandi_000458.py
python scripts/test6_claar.py
```

The IBL download reads 19.5 GB and keeps 81 MB of tables and the spike counts;
the pupil files add 0.76 GB. The DANDI script reads 11.89 GB over HTTP and keeps
0.3 GB. `test1_ibl.py` and `arousal_ibl.py` take several hours and can be
interrupted: a row already written to `results/` is not computed again.

```
python data/download_mashour_2021.py
python scripts/test4_mashour.py
```

The download is 34 kB and the script takes a few seconds.

```
python data/download_ds006623.py
python scripts/test7_huang.py
```

The download is 8.9 MB in 1759 small files and takes about ten minutes; no image
is fetched.

```
python -m pip install -e ".[imaging]"
python data/download_ds005883.py
python data/download_test5_atlases.py
python scripts/test5_cospine.py
```

The downloads are 7.1 GB and 74 MB. The script aligns the atlases to each of the 39
participants, about half an hour with four processes, and keeps 1 MB in
`data/derived/`; a participant already done is not aligned again.
`scripts/test5_cospine_ants.py` repeats the test with a second alignment, by ANTs, in
an environment of its own that its header describes (about 8 minutes).

## Not done yet

- Test 7 on OpenNeuro ds003171, the second data set its frozen file names: the
  files hold no dose and no response, and the images are not analysed.
- The manuscript in `paper/` is a draft in Markdown: its sections on tools and
  acknowledgements are not written and no PDF is built from it.
- An anatomical view of the two models. The pages of `scripts/video_gate.py` and
  `scripts/page_lesions.py` are generated, not published.

## Development

```
ruff check .
ruff format --check .
pytest
```

Tests that need the data files are skipped when these files are missing.

## References

- Dehaene S, Changeux JP (2005). Ongoing spontaneous activity controls access
  to consciousness: a neuronal model for inattentional blindness. PLoS Biol
  3(5): e141.
- Devor M, Baron M (2026). Brainstem theory of consciousness. The
  Neuroscientist. doi:10.1177/10738584261470362
- Claar LD, Rembado I, Kuyat JR, Russo S, Marks LC, Olsen SR, Koch C (2023).
  Cortico-thalamo-cortical interactions modulate electrically evoked EEG
  responses in mice. eLife 12: RP84630. doi:10.7554/eLife.84630
- Edlow B, Kinney H (2023). Harvard Ascending Arousal Network Atlas, version
  2.0. Dryad. doi:10.5061/dryad.zw3r228d2
- Huang Z, Tarnal V, Fotiadis P, Vlisides PE, Janke EL, Puglia M, McKinney AM,
  Jang H, Dai R, Picton P, Mashour GA, Hudetz AG (2026). An open fMRI resource
  for studying human brain function and covert consciousness under anesthesia.
  Sci Data 13: 127. doi:10.1038/s41597-025-06442-2
- International Brain Laboratory (2025). A brain-wide map of neural activity
  during complex behaviour. Nature 645: 177-191. doi:10.1038/s41586-025-09235-0
- Mashour GA, Palanca BJA, Basner M, Li D, Wang W, Blain-Moraes S, Lin N,
  Maier K, Muench M, Tarnal V, Vanini G, Ochroch EA, Hogg R, Schwartz M,
  Maybrier H, Hardie R, Janke E, Golmirzaie G, Picton P, McKinstry-Wu AR,
  Avidan MS, Kelz MB (2021). Recovery of consciousness and cognition after
  general anesthesia in humans. eLife 10: e59525. doi:10.7554/eLife.59525
- Minert A, Devor M (2016). Brainstem node for loss of consciousness due to
  GABA(A) receptor-active anesthetics. Exp Neurol 275(Pt 1): 38-45.
  doi:10.1016/j.expneurol.2015.10.001
- Senk J, Kriener B, Djurfeldt M, Voges N, Jiang HJ, Schüttler L, Gramelsberger G,
  Diesmann M, Plesser HE, van Albada SJ (2022). Connectivity concepts in neuronal
  network modeling. PLoS Comput Biol 18(9): e1010086.
  doi:10.1371/journal.pcbi.1010086
- Steinmetz NA, Zatka-Haas P, Carandini M, Harris KD (2019). Distributed coding
  of choice, action, and engagement across the mouse brain. Nature 576: 266-273.
  doi:10.1038/s41586-019-1787-x
- Wei Z, Lin X, Zhang L, Guo L, Liu J, Hu L, Liu Y, Kong Y (2025). CoSpine open
  access simultaneous cortico-spinal fMRI database of thermal pain and motor
  tasks. Sci Data 12: 1696. doi:10.1038/s41597-025-05982-x
- Klatzmann U, Froudist-Walsh S, Bliss DP, Theodoni P, Mejías J, Niu M,
  Rapan L, Palomero-Gallagher N, Sergent C, Dehaene S, Wang XJ (2025). A
  dynamic bifurcation mechanism explains cortex-wide neural correlates of
  conscious access. Cell Rep 44(3): 115372. doi:10.1016/j.celrep.2025.115372

## Citing

See [CITATION.cff](CITATION.cff). The data sets and articles used are listed
above and in [data/README.md](data/README.md); please cite them as well.

## License

BSD 3-Clause. See `LICENSE`.
