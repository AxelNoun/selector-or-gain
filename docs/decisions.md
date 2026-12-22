# Modelling decisions

"The article" is Klatzmann et al. (2025), doi:10.1016/j.celrep.2025.115372. "The
authors' code" is `ulyssek/atoum` on GitHub, commit `8cff5b8`, which has no license:
it was read and run for comparison, and none of it is copied here.

Rule: the article prevails. The authors' code fills what the article leaves out, and
overrides it only in decision 1. No parameter was adjusted to approach a published
result.

Rates below come from `scripts/sensitivity_detection.py` (200 trials per intensity,
seed 2) unless stated otherwise. Brackets are 95% Wilson intervals. These comparisons
are exploratory: they describe the model and are not hypothesis tests.

## 1. Long-range inhibition is ten times the printed value (2026-12-22)

Table S1 prints G_I_NMDA = 10.5 pA and G_I_AMPA = 105 pA. The authors' code uses 105
and 1050 pA. We use the values of the code.

Reason: with the printed values the model does not show the regime described in the
article. After a 250 pA stimulus, V1 stays at 46.9 Hz until the end of the trial and
every trial is a hit (1.00 [0.98, 1.00]), whereas the article reports that V1 returns
to baseline and that sustained activity is restricted to association areas. With the
values of the code, V1 returns to 0.03 Hz. A misprint in the table is the likely
explanation; the authors have not confirmed it.

This was found by comparing noise-free trajectories, not by searching parameters.

## 2. Noise amplitude (2026-12-22)

Equation 12 and Table S1 give 2.5 pA without a time unit. The authors' code adds 2.5
pA times a standard normal draw at each 0.5 ms step. We scale this increment with the
square root of the step, so that the process does not depend on it. The stationary
standard deviation is 3.78 pA at 0.5 ms.

## 3. Saturation of long-range input (2026-12-22)

Equation 16 applies F to the sum of NMDA and AMPA currents, equation 20 to each of
them. We follow equation 16, as the authors' code does. Equation 20 gives a rate of
0.66 [0.59, 0.72] at 250 pA instead of 0.54 [0.47, 0.60], and 0.83 [0.77, 0.87]
instead of 0.71 [0.64, 0.76] at 400 pA.

The authors' code also limits the long-range input of I to 0 to 300 pA. The article
does not mention it and it is not applied here. This input is never negative, and its
maximum over 60 trials at 500 pA was 30.6 pA, far from the limit.

## 4. Spine count gradient (2026-12-22)

The article rescales counts to the range 0 to 1. The authors' code divides by the
maximum. We follow the article. The rule of the code lowers the detection rate to
0.28 [0.22, 0.35] at 250 pA and 0.51 [0.44, 0.58] at 400 pA.

## 5. Local coupling (2026-12-22)

The article prints rounded values (0.91, 480 and 4800 pA). The authors' code uses
0.90909, 484 and 4840 pA. We keep the printed values. The unrounded ones raise the
rate to 0.74 [0.67, 0.79] at 250 pA and 0.89 [0.84, 0.93] at 400 pA. A 1% change in
coupling therefore moves the curve by more than the sampling error of 200 trials.

## 6. Integration step and trial timing (2026-12-22)

The article gives neither the step nor the trial duration. We use explicit Euler with
0.5 ms, the step of the authors' code, 200 ms before the stimulus and 1000 ms after
its onset. Halving the step gives 0.57 [0.50, 0.63] at 250 pA. The hit criterion of
the article and that of the authors' notebook (above 20 Hz, 400 ms after onset)
disagree on at most 2 of 200 trials at any intensity in the reference model.

## 7. Vigilance amplitude (2026-12-22)

The article gives no amplitude, so vigilance is a swept variable and is zero in the
reference curve. Detection rates at 400 pA:

| Vigilance (pA) | Rate |
| --- | --- |
| -5 | 0.06 [0.03, 0.10] |
| -2 | 0.44 [0.37, 0.51] |
| 0 | 0.71 [0.64, 0.76] |
| 1 | 0.82 [0.76, 0.87] |
| 2 | 0.88 [0.83, 0.92] |
| 5 | 0.98 [0.94, 0.99] |
| 10 | 1.00 [0.98, 1.00] |

No trial without a stimulus was a hit, from -5 to 10 pA.

## A fragility of the hierarchy fit, found while testing

On synthetic data, the order in which the draws are consumed changes the fit: over
the 120 possible orders, one failed to converge and one left the estimate outside the
tolerance, so the test failed about 1.7% of runs. The test now iterates over a sorted
sequence rather than a set, whose order depends on PYTHONHASHSEED, and the estimate is
identical to the last bit across hash seeds.

The real data are unaffected, since the builder reads them in file order, but the
optimiser is evidently close to its limits on some inputs. A failure to converge is
raised rather than silently returned, which is the behaviour to keep.

## Agreement with the article and with the authors' code

Implementation. With the parameters, spine rule and connectivity file of the authors'
code, its inhibitory threshold of 252.03 pA, and its update order (gating variables
and noise first, then currents, then rates), this implementation gives the same
noise-free E1 rates in all 40 areas, over 600 ms and for four intensities, within 1e-11
Hz. The comparison script is not distributed because it runs unlicensed code.

Reproduced from the article, with 400 trials per intensity and seed 1
(`scripts/figure_detection_curve.py`):

- V1 follows stimulus intensity and returns to baseline on hits and misses.
- Late activity in 9/46d is either high or near zero.
- The detection rate rises with intensity and a logistic curve is not rejected
  (deviance 12.4, 9 degrees of freedom, p = 0.19). Its upper asymptote is free.

Not reproduced:

- The detection rate levels off at 0.63. The article reports about 80% for its strong
  stimulus (Figure 2B), without giving its intensity in the legend. Decisions 3, 5
  and 7 each change this plateau by a comparable amount, so the cause cannot be
  identified from the published information.
- The article reports hit trials at approximately 40 Hz in the late frontoparietal
  network. Here hits settle near 30 Hz in 9/46d. Over 49 hits at 500 pA, 15 of the 40
  areas stay above 15 Hz, with a median of 29.4 Hz and a maximum of 44.1 Hz (OPRO).

Using pooled counts, a logit link and no SUB or PIR in `data/build_connectivity.py`,
which matches the connectivity file of the authors, leaves the plateau unchanged: no
rate moves by more than 0.01.
