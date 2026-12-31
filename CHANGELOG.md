# Changelog

## Unreleased

- Repository structure: packaging, linting, tests and continuous integration.
- Connectivity matrices (FLN, SLN, hierarchy) built from tract-tracing counts.
- Forty-area cortical model after Klatzmann et al. (2025).
- Vigilance current, the brainstem of model B.
- Detection task, detection curve figure and sensitivity analysis.
- Brainstem of model A: reversible mesopontine switch, competitive selector,
  graded marking, ascending readout and direct input; GABA-A factor of model B.
- Free parameters of both models counted; variant A-prime counted apart.
- Three-way decision rules of the tests, with intervals at 98.75 percent.
- Predictions of the seven tests, frozen before any data set was opened.
- Null-corrected decoder; tests 1 and 2 on Steinmetz et al. (2019), with pupil
  area as a covariate; test 3 on the doses of Minert and Devor (2016).
- Replication of test 1 on the IBL Brain-Wide Map, with pupil diameter as a
  covariate; test 6 on DANDI 000458.
- Comparison of detection rates under the settings of the authors' code.
- Test 4 on the source data of Mashour et al. (2021).
- Test 7 on the behavioural files of OpenNeuro ds006623.
- Test 5 on the brain images of CoSpine (OpenNeuro ds005883), exploratory; optional
  dependencies `imaging` (DIPY, NiBabel).
- Check of test 5 with a second alignment, by ANTs.
- Figures of the predictions and of the seven tests, one script each; optional
  dependency `figures` (Matplotlib).
- Page of lesion extent and dose under each model, with two sliders.
- Video and page of two competing streams under each model, drawn by neurovisnn;
  optional dependency `video`.
- Draft of the manuscript in `paper/`, with the source of every number in it.
- Python 3.12 is required: the pinned scikit-learn does not support 3.11.
