# Preparation scripts

Simulations and synthetic-data checks run before any data set was opened. Their
outputs are the numbers quoted in `docs/decisions.md` and in the prediction
files. The prediction files are frozen and cite these scripts by the names they
had when the predictions were written, so the file names are kept as they were.

Each script prints a table on standard output and writes no file. Run them from
the root of the repository, after the data files of `data/README.md` are in
place (the header of each script says which it reads; many read none):

```
python scripts/preparation/<name>.py [arguments]
```

The header of each script gives its arguments, what it consumes and the
assumption it rests on. All seeds are fixed in the scripts; the optional seed
argument repeats a run on another seed.

| Script | Cited in | Arguments of the quoted runs |
| --- | --- | --- |
| `additif_contre_multiplicatif.py` | decision 12 | none |
| `additif_contre_multiplicatif_calibrage_fin.py` | decision 12 (factor 1.125) | none |
| `fenetre_amplitude.py` | decision 15, `tests/test_selection.py` | none |
| `voie_montante.py` | `tests/test_ascending.py` | none |
| `fenetre_bruit.py` | decisions 20 and 22 (not named there), `calibration_conditions.py` | none; then seeds 1 to 4, and seed 20261227 with amplitudes `30` and `45` |
| `calibration_conditions.py` | prediction of test 1 | base and gain: `0 5.011`, `125 0.294`, `130 0.194`, `135 0.114`; seeds 20261227, 1, 2 |
| `test1_rendement_attendu.py` | prediction of test 1 | none |
| `lesion_b.py` | prediction of test 3 | none |
| `test5_douleur.py` | prediction of test 5 | seeds 20261227, 1, 2 |
| `test6_stimulation.py` | prediction of test 6 | seeds 20261227, 1, 2 |
| `test6_duree.py` | decision 30, prediction of test 6 | seeds 20261227, 1, 2 |
| `test7_transition.py` | prediction of test 7 | seeds 20261227, 1, 2 |
| `test7_variante.py` | decision 30, prediction of test 7 | seeds 20261227, 1, 2; then the same seeds with factors `1.05,1.1,1.15` and `2.0,3.0` |
| `variante_autres_tests.py` | decision 30, predictions of tests 3 and 4 | seeds 20261227, 1, 2 |
| `regle_decision_taux.py` | decision 31 | none |
| `regle_intervalles.py` | decision 32 | `gaussian` or `skewed`, then `0.0` or `0.5` |
| `regle_niveau_part.py` | decision 32 | none |

The scripts below are not cited by name; they produced other numbers of
`docs/decisions.md` and of the result files.

| Script | What it measures | Arguments of the stored runs |
| --- | --- | --- |
| `bistabilite_cortex_b.py` | bistability of the cortex of B without any switch | none |
| `divergence_a_b.py` | whether A and B diverge on an observable, at equal total current | none |
| `divergence_controle.py` | the same at equal dose per population | none |
| `symetrie_b.py` | structural bias between the two selective populations | none |
| `balayage_bascule.py` | hysteresis cycle of the switch against its two computed thresholds | none |
| `verif_bascule_pr.py` | independent check of the switch equations of Phillips and Robinson | none |
| `lesion_mpta.py` | effect of a lesion of the effector population on the induction threshold | none |
| `sensibilite_dose_drive.py` | dose increase needed for a given increase of the drive | none |
| `ancrage_occupation.py` | dose factor after lesion anchored on published concentration-effect values | none |
| `detection_un_flux.py` | detection curve of the model for a single stream | none; `20261227 105,110,115,118,122,125,128`; seeds 1 to 4 with `110,115,118,122,125,128,130` |
| `calibration_grille.py` | two-stream detection surface, cortex alone | base then gaps: `0 118,122,124,125,126,128,135`, `100 20,23,25,27,30,40`, `115 0,5,8,10,12,15,20`, `125 0,2,4,6,8,12,20`, `130 0,2,3,4,5,6,8,15`, `135 0,1,2,3,4,5,8`, `140 0,0.5,1,2,3,5` |
| `calibration_ajustement.py` | affine contrast to current map fitted on the outputs of `calibration_grille.py` | the directory holding those outputs, saved as `calibration_grille.a<base>.txt` in UTF-8 |
| `test1_stimulus_unique.py` | test 1 with a single stimulus | seeds 20261227, 1, 2 |
| `test1_inclusion_sensibilite.py` | session count of test 1 under other readings of the frozen rule (exploratory) | none |
| `ordre_temporel.py` | test 2, order of the separation in the brainstem and of the frontal ignition | seeds 20261227, 1, 2, 3 |
| `test2_gain_fluctuant.py` | test 2 under a gain that fluctuates from trial to trial | seeds 20261227, 1, 2 |
| `test3_numerisation_fig4c.py` | reading of Figure 4C of Minert and Devor (2016); the image is not distributed | path of the cropped image |
| `test3_verdict.py` | frozen rule applied to those values, with an earlier sensitivity analysis | none |
| `test4_recuperation.py` | test 4, order in which areas recover their response | seeds 20261227, 1, 2 |
| `regle_bootstrap_taux.py` | error rates of the bootstrap form of the rule, rejected in decision 31 | noise `0.5`, `1.0`, `2.0` |

`test3_numerisation_fig4c.py` needs Pillow, which the package does not otherwise
use: `pip install -e ".[preparation]"`.

`_common.py` holds what several scripts of tests 2 to 7 share, and
`verdict_bootstrap.py` is the rejected bootstrap form of the decision rule, kept
so that `regle_bootstrap_taux.py` still runs.

`regle_decision_taux.py` measures the rule at the interval level it had when
decision 31 was written, 98.33%; decision 32 then raised it to 98.75%.
