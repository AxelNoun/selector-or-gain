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

Model A is not implemented.

## Reproducing the figures

Two input files cannot be redistributed. [data/README.md](data/README.md) explains
how to obtain them and build the connectivity matrices. Then:

```
python scripts/figure_detection_curve.py
```

writes the detection curve to `results/` (1 to 2 minutes with four processes).
`python scripts/sensitivity_detection.py` regenerates the rates quoted in
`docs/decisions.md`.

## Not done yet

- Brainstem selector and state switch (model A).
- Predictions of both models, written before each dataset is opened.
- Tests on open datasets.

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
- Klatzmann U, Froudist-Walsh S, Bliss DP, Theodoni P, Mejías J, Niu M,
  Rapan L, Palomero-Gallagher N, Sergent C, Dehaene S, Wang XJ (2025). A
  dynamic bifurcation mechanism explains cortex-wide neural correlates of
  conscious access. Cell Rep 44(3): 115372. doi:10.1016/j.celrep.2025.115372

## License

BSD 3-Clause. See `LICENSE`.
