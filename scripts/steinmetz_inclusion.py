"""List the sessions of Steinmetz et al. (2019) kept by the frozen rules.

Consumes: data/raw/steinmetz/9974357 (see data/download_steinmetz.py)
Produces: a table on standard output, one row per session, then the number of
          sessions and animals left after each rule.
Assumption: a missed trial has a stimulus on one side, no registered response
            and no wheel movement from -50 to 400 ms around stimulus onset.

Usage: python scripts/steinmetz_inclusion.py
"""

from pathlib import Path

import numpy as np

from selector_or_gain.analysis import steinmetz as sz

ROOT = Path(__file__).resolve().parents[1] / "data" / "raw" / "steinmetz" / "9974357"
STRICT_PER_SIDE = 12


def sides(session: sz.Session, mask: np.ndarray) -> tuple[int, int]:
    left = int(np.sum(mask & (session.contrast_left > 0)))
    return left, int(np.sum(mask)) - left


def main() -> None:
    folders = sorted(ROOT.glob("nicklab/Subjects/*/*/001/alf"))
    if not folders:
        raise SystemExit(f"no session under {ROOT}")
    steps = {
        "sessions of the article": [],
        f"{sz.TEGMENTUM} with {sz.MIN_UNITS} neurons": [],
        f"and {sz.CONTROL} with {sz.MIN_UNITS} neurons": [],
        f"and {sz.MIN_MISSED} missed trials": [],
        f"and {sz.MIN_MISSED_PER_SIDE} on each side": [],
        f"variant: {STRICT_PER_SIDE} on each side": [],
    }
    print("animal date trials one-sided no-response still engaged L/R MRN VISp")
    for folder in folders:
        s = sz.load_session(folder)
        counts = sz.region_counts(s)
        no_response = sz.one_sided(s) & (s.choice == 0)
        kept = sz.missed(s)
        left, right = sides(s, kept)
        tegmentum, control = counts.get(sz.TEGMENTUM, 0), counts.get(sz.CONTROL, 0)
        print(
            s.animal,
            s.date,
            s.stimulus_times.size,
            int(sz.one_sided(s).sum()),
            int(no_response.sum()),
            int(sz.missed(s, engaged_only=False).sum()),
            int(kept.sum()),
            f"{left}/{right}",
            tegmentum,
            control,
        )
        passed = [
            True,
            tegmentum >= sz.MIN_UNITS,
            control >= sz.MIN_UNITS,
            left + right >= sz.MIN_MISSED,
            min(left, right) >= sz.MIN_MISSED_PER_SIDE,
        ]
        for name, ok in zip(steps, np.cumprod(passed), strict=False):
            if ok:
                steps[name].append(s.animal)
        if sz.enters(s) != bool(np.prod(passed)):
            raise SystemExit(f"{s.animal} {s.date}: the two counts disagree")
        if sz.enters(s, per_side=STRICT_PER_SIDE):
            steps[f"variant: {STRICT_PER_SIDE} on each side"].append(s.animal)
    print()
    for name, animals in steps.items():
        print(f"{name}: {len(animals)} sessions, {len(set(animals))} animals")


if __name__ == "__main__":
    main()
