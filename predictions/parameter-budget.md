# Parameter budget

Committed before any dataset is opened, as the project requires. The figures
here are produced from `src/selector_or_gain/budget.py` and checked against it by
`tests/test_budget.py`, so this document cannot claim a count the code does not
hold.

## The count

**Model A carries five free parameters, model B three.** The preparation report
projected three against two; that projection was wrong on two counts, both
established by measurement and recorded in `docs/decisions.md`.

| Parameter | A | B | Where the value comes from |
| --- | :-: | :-: | --- |
| Vigilance amplitude | | x | Absent from the article and from the code template. The saved runs put it between 0 and 700 pA, mostly 65 to 105. |
| Vigilance GABA factor | | x | Multiplicative factor on the GABA_A conductances of the cortex, `vigilance_gaba`. One leaves the shared cortex unchanged; no value is fitted yet. |
| Marking amplitude | x | | The counterpart of the vigilance amplitude. 60 pA, decision 15. |
| Hierarchy threshold | x | x | Shared by decision 13, so that the two models reach the same areas. Counted on both sides, since neither gains from it. |
| Reciprocal inhibition | x | | 26.5, the smallest value meeting both targets of Mysore and Knudsen (2012). |
| Divisive inhibition | x | | 1.0. Decision 16b: it constrains the circuit in its own right and the reciprocal term cannot compensate for it. |
| Sensory readout | x | | Maximum rather than mean over the sensory areas. Discrete, and counted. |

The cortex counts for neither model: its parameters are those of Klatzmann et
al., Table S1, or are recorded as departures. The switch counts for neither: its
parameters come from Phillips and Robinson via Skeldon et al., and are frozen by
commit before step 3. The ascending limb adds nothing at all, because it reads
the cortical current in the unit equation 22 already takes and reuses the
threshold the marking needs.

## Why the gap is not closed by trimming model A

Three of A's four extra parameters are the model. Reciprocal inhibition *is* the
claim that selection depends on relative strength; remove it and the boundary
stops following the reference stimulus, the failure Mysore and Knudsen report at
a displacement ratio of 0.03. The divisive coefficient decides whether the fall
can be switch-like at all. The readout decides whether the brainstem has any
window in which to act before the cortex resolves the competition by itself.
Fixing any of them to make the counts match would be fitting the comparison, not
the model.

## What is done about it instead

1. **Model B has the third parameter it wants anyway**, a multiplicative factor
   on the GABA_A conductances, since B is also meant to describe anaesthesia and
   since its vigilance current is additive rather than multiplicative. It is
   implemented and counted above.
2. **The gap that remains, two parameters, is reported, not hidden.** Any claim
   of an equal count would be false.
3. **The primary criterion is out-of-sample predictive log-likelihood** on
   sessions held out before fitting, with AIC and BIC reported second.
   Cross-validation already penalises the extra flexibility, so equality of
   counts is a precaution taken on top of it, not the condition of a valid
   comparison. The preprint must say it in those terms.

## A declared variant, counted apart

Simulations run before any data showed that model A as specified does not
silence the cortex when its switch turns off (decision 28 of
`docs/decisions.md`). Model A is left as specified and remains the model of
record. A variant is declared next to it, after the fact and labelled as such:
on the sleep branch of the switch the GABA_A conductances of the cortex are
scaled by one factor, `cortex_under_switch`.

**Variant A-prime carries six free parameters**: the five of model A and that
factor. It is not in the table above, and every result will be reported for
model A first and for the variant second.

## One parameter of test 5 alone

**Test 5 adds one parameter to each model**: the gain from stimulus temperature
to input current. It enters the selector directly in model A and somatosensory
cortex in model B. No other test feeds a graded physical stimulus into the
models, so it is counted for test 5 only, six against four, and the difference
between the models is unchanged at two.

## What would change this document

Nothing foreseen. The supplementary table of Mysore and Knudsen (2012) was
expected to let the divisive and reciprocal coefficients be declared as read
from the literature, taking model A from five to three. It was obtained and
read on 2026-12-29 and does not: its coefficients belong to another response
function and another form of inhibition (decision 34 of `docs/decisions.md`).
The count stays at five.
