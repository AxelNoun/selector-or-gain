"""Test 1: how many sessions of Steinmetz et al. 2019 would pass the inclusion
rule on missed trials, from the published numbers alone?

Consumes: nothing (no open data; numbers of the article, main text).
Produces: a table on standard output.
Assumption: several, all declared:
- 9,538 trials over 39 sessions (legend of Figure 1c), that is 245 per session;
- 16 equiprobable contrast conditions (NOT published in the text that was read:
  this is an assumption), 3 of which have a single stimulus on each side;
- rate of missed trials per session: 10.1 +/- 8.3 % at high single contrast,
  29.8 +/- 19.8 % at low single contrast (mean +/- standard deviation over 39
  sessions); the medium contrast is not published: bracketed by these two rates;
- rates drawn per session from a beta distribution with the same mean and
  standard deviation, a single draw per session and per contrast, common to the
  two sides;
- no exclusion (disengaged trials, movements before 400 ms): the numbers are
  therefore upper bounds.

Usage: python scripts/preparation/test1_rendement_attendu.py
"""

import numpy as np

SEED = 20261229
SESSIONS = 200_000
TRIALS_PER_SESSION = round(9538 / 39)
CONDITIONS = 16
HIGH = (0.101, 0.083)
LOW = (0.298, 0.198)
MRN_RECORDINGS = 11  # Extended Data Table 1


def beta(mean: float, sd: float, rng, n: int) -> np.ndarray:
    k = mean * (1 - mean) / sd**2 - 1
    if k <= 0:
        raise ValueError("standard deviation incompatible with a beta distribution")
    return rng.beta(mean * k, (1 - mean) * k, n)


def main() -> None:
    rng = np.random.default_rng(SEED)
    per_condition = rng.binomial(TRIALS_PER_SESSION, 1 / CONDITIONS, (2, 3, SESSIONS))
    print(
        f"{TRIALS_PER_SESSION} trials per session, "
        f"{TRIALS_PER_SESSION / CONDITIONS:.1f} per condition"
    )
    for name, medium in (
        ("medium contrast = high-contrast rate", HIGH),
        ("medium contrast = low-contrast rate", LOW),
    ):
        rates = np.stack(
            [
                beta(*LOW, rng, SESSIONS),
                beta(*medium, rng, SESSIONS),
                beta(*HIGH, rng, SESSIONS),
            ]
        )
        # (side, session)
        misses = rng.binomial(per_condition, rates[None]).sum(axis=1)
        r12 = (misses >= 12).all(axis=0).mean()
        r5 = ((misses.sum(axis=0) >= 12) & (misses >= 5).all(axis=0)).mean()
        print(
            f"{name}: misses per side, median {np.median(misses):.0f}, "
            f"mean {misses.mean():.1f}"
        )
        print(
            f"   rule 12 per side            : {r12:.3f} of sessions, "
            f"i.e. {MRN_RECORDINGS * r12:.1f} of the {MRN_RECORDINGS} MRN recordings"
        )
        print(
            f"   rule 12 in total, 5 per side: {r5:.3f} of sessions, "
            f"i.e. {MRN_RECORDINGS * r5:.1f} of the {MRN_RECORDINGS} MRN recordings"
        )


if __name__ == "__main__":
    main()
