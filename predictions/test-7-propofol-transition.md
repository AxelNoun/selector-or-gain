# Test 7: transition under propofol

Status: **frozen on 2026-12-29**, by the commit that adds this file; not modified afterwards.
Calibration test: both models must pass it.

Date written: 2026-12-27
Commit of the models used: 4a90388
Dataset: OpenNeuro ds006623 (26 volunteers, propofol at rising doses) and
ds003171 (four levels from wakefulness to recovery). Not opened.
Species: human

## Measure

The dose at which the response to a stimulus is lost, the dose at which it
returns, and the difference between the two.

## What both models must reproduce

The loss of the response, its return, and their asymmetry: the response returns
at a lower dose than the one at which it was lost.

## What the models do

Each model has one of the two properties and lacks the other.

Model A has the asymmetry and not the loss. Its switch turns off at 2.46 mV on
the way up and back on at 1.45 mV on the way down, a ratio of 1.70 (ramp in
steps of 0.1 mV: awake up to 2.5, off from 2.6, awake again at 1.4). But turning
the switch off only removes the marking, and the cortex still ignites: with
100 trials, 0.57 of trials ignite with the marking and 0.43 without at 122 pA,
0.82 and 0.79 at 125 pA, 1.00 and 1.00 at 250 pA.

Model B has the loss and not the asymmetry. With the GABA_A factor raised in
steps of 0.05 and the state of the cortex carried from one step to the next,
ignition at 250 pA is lost between 1.40 (1.00 of trials) and 1.50 (0.00), with
0.15 at 1.45. On the way down it is back between 1.50 (0.00) and 1.40 (0.95),
with 0.40 at 1.45. Loss and return happen at the same dose within one step
(20 trials, script `test7_transition.py`).

Variant A-prime, declared after these simulations (decision 29 of
`docs/decisions.md`), has both. With the cortex inhibited on the sleep branch
of the switch by a factor of 1.2 or 1.5, the response to 125 pA and to 250 pA
is lost at 2.6 mV on the way up and back at 1.4 mV on the way down, on three
seeds of 20 trials (script `test7_variante.py [seed] [factors]`). The two doses
are those of the switch and do not depend on the factor. The factor only has a
floor: at 1.05, 1.1 and 1.15 the response to 125 pA is lost and regained at the
same doses, but the response to 250 pA is never lost, on three seeds (decision
30). At 2.0 and 3.0 the result is that of 1.2 and 1.5. With a factor of 1.0, which is model A as specified, it is never lost.

## Decision rule

Calibration, not discrimination. Neither model of record passes as it stands;
the variant passes and is reported second, as a post hoc variant. The gap is
informative: an anaesthetic that acts on the switch alone does not silence this
cortex, and one that acts on the cortex alone has no memory of its direction.

## Controls

fMRI has a temporal resolution of about a second and cannot speak to the speed
of the transition. In model B the dose is a conductance factor and in model A a
drive in mV, so only the presence of an asymmetry is compared. Repeated on seeds
1 and 2: under B loss and return both fall at 1.45 (0.35 and 0.45 of trials on
the way up, 0.30 and 0.25 on the way down); under A 0.79 and 0.77, then 0.85 and
0.82 of trials ignite at 125 pA with and without the marking.

## Declared before the data

The factor of the variant is not fitted and does not need to be: it has a floor
between 1.15 and 1.2, and from 1.2 to 3.0 the doses of loss and return are the
same (decision 30 of `docs/decisions.md`). It stays a counted parameter.
