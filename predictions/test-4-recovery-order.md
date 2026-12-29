# Test 4: order of recovery

Status: **frozen on 2026-12-29**, by the commit that adds this file; not modified afterwards.

Date written: 2026-12-27
Commit of the models used: 4a90388
Dataset: source data of Mashour et al. 2021 (60 volunteers, 30 anaesthetised,
return of cognitive functions after three hours). Not opened.
Species: human

## Measure

The order in which cognitive functions return after general anaesthesia, simple
ones against executive ones.

## Prediction of model A

No ordering from simple to executive. In model A the anaesthetic acts on the
switch and leaves the cortex unchanged, so most areas respond whether the switch
is on or off. With 250 pA on one stream, 28 areas are active with the marking
and 7 of them lose more than half of their rate without it: areas 2, F1, STPc,
F3, PBr, 25 and 45A (20 trials, script `test4_recuperation.py [seed]`). On two
more seeds the count is 7 and 6; areas 2, F1, STPc, PBr, 25 and 45A are lost on
all three seeds and F3 on two. Those seven
return together when the switch turns back on. They are somatomotor, temporal
and ventral frontal areas; the dorsolateral prefrontal areas (46d, 9/46d, 8B)
are not among them and are never lost.

Variant A-prime (decisions 29 and 30) predicts a return in one block. When the
switch turns back on, the factor returns to 1 and the marking resumes at once.
With 250 pA on one stream and a factor of 1.2, 18 areas recover and all reach
half of their awake rate within 13 ms; with a factor of 1.5, 22 to 25 areas
recover within 20 ms. The latency does not follow the hierarchy: Spearman rho
between -0.24 and 0.12 over the two factors and three seeds, p of 0.34 or more
(n = 18 to 25, 20 trials, script `variante_autres_tests.py [seed]`). Areas 2,
F1, 25, PBr and OPRO come last on every seed. A spread of 20 ms is below what
the recovery data can resolve, so the variant predicts no order either.

This contradicts the first formulation of the test, written before the models
existed, which had model A predict simple functions before executive ones. The
simulation prevails.

## Prediction of model B

Prefrontal areas return early, with the bulk of the cortex; somatomotor areas
return last. As the GABA_A factor falls from 1.60, an area counts as back at the
largest factor at which it reaches half of its awake rate (20 trials, 250 pA,
vigilance 60 pA):

| Areas | Factor at which the response is back |
| --- | --- |
| V1, V6 | 1.60, never lost |
| TEpd, MT, 7b, LIP, V4 | 1.48 to 1.58 |
| 9/46d, 8B, 24c, OPRO, STPr, 7a, 7m, V2, 45A | 1.44 to 1.46 |
| 9/46v, ProM, F7, F2 | 1.36 to 1.42 |
| F3, 46d, F5, PBr | 1.24 to 1.28 |
| 25, STPc | 1.12 to 1.18 |
| 2, F1 | 1.06 |

The order does not follow the hierarchy: Spearman rho = -0.114, p = 0.563, 28
areas; on two more seeds, rho = -0.061 (p = 0.757) and -0.050 (p = 0.801). The
return factors of the table move by 0.02 at most between seeds for the areas
checked (2, F1, STPc, 25, 46d, PBr, F3, 9/46d, 8B, OPRO, V1).

## Decision rule

The two models agree that executive functions are not the last to return, so
this test does not separate them. A return of executive functions after simple
ones would count against both. An early return of executive functions, which is
what Mashour et al. report, is compatible with both.

## Controls

The areas are those of the macaque cortex of the model and the data are human
behaviour: the link from an area to a cognitive function is an interpretation,
not a measurement. Three seeds of 20 trials (20261227, 1 and 2). The seven areas that depend on the marking in model
A are the same that return last in model B, which suggests a property of the
shared cortex rather than of either brainstem.
