# selector-or-gain

## Question

Does the brainstem select which stream of information gains access to
cortex-wide processing, or does it only set a global level of vigilance for a
cortex that selects on its own?

Two models share the same simulated cortex and differ only in where selection
takes place:

- Model A places a selector in the mesopontine tegmentum. It is this project's
  formalisation of the brainstem theory of Devor and Baron (2026).
- Model B lets the cortex select through ignition, following Dehaene and
  Changeux (2005) and Klatzmann et al. (2025). The brainstem contributes a
  single vigilance current. Dehaene and Changeux relate vigilance to ascending
  systems of the brainstem, basal forebrain and hypothalamus. Klatzmann et al.
  include a vigilance current without assigning it to any structure, so its
  attribution to the brainstem alone is a simplification made here.

The project tests a functional role (selector or gain). It makes no claim
about subjective experience.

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

The predictions of both models for seven tests were frozen on 2026-12-29, before
any data set was opened ([predictions/](predictions/)). Results so far, each in a
`.result.md` file beside its prediction:

| Test | Data | Result |
| --- | --- | --- |
| 1, side of the stimulus in the brainstem on missed trials | Steinmetz et al. 2019 | inconclusive: 2 animals, 3 required |
| 2, detected against missed trials before movement | Steinmetz et al. 2019 | inconclusive: the positive control is not detected |
| 3, lesion of the switch and anaesthetic dose | Minert and Devor 2016, Figure 4C | for A, on values read from a figure |

## Reproducing the figures

Two input files cannot be redistributed. [data/README.md](data/README.md) explains
how to obtain them and build the connectivity matrices. Then:

```
python scripts/figure_detection_curve.py
```

writes the detection curve to `results/` (1 to 2 minutes with four processes).
`python scripts/sensitivity_detection.py` regenerates the rates quoted in
`docs/decisions.md`.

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

## Not done yet

- Replication of test 1 on the IBL Brain-Wide Map.
- Tests 4 to 7.

## Development

```
python -m pip install -e ".[dev]"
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
- Minert A, Devor M (2016). Brainstem node for loss of consciousness due to
  GABA(A) receptor-active anesthetics. Exp Neurol 275(Pt 1): 38-45.
  doi:10.1016/j.expneurol.2015.10.001
- Steinmetz NA, Zatka-Haas P, Carandini M, Harris KD (2019). Distributed coding
  of choice, action, and engagement across the mouse brain. Nature 576: 266-273.
  doi:10.1038/s41586-019-1787-x
- Klatzmann U, Froudist-Walsh S, Bliss DP, Theodoni P, Mejías J, Niu M,
  Rapan L, Palomero-Gallagher N, Sergent C, Dehaene S, Wang XJ (2025). A
  dynamic bifurcation mechanism explains cortex-wide neural correlates of
  conscious access. Cell Rep 44(3): 115372. doi:10.1016/j.celrep.2025.115372

## License

BSD 3-Clause. See `LICENSE`.
