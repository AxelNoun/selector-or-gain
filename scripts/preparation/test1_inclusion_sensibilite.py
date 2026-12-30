"""Test 1: sensitivity of the number of sessions to the possible readings of the
frozen rule (exploratory, no verdict; does not change the rule of record).

Consumes: data/raw/steinmetz/9974357 (read only).
Produces: a table on standard output.
Assumption: readings of "missed trial" that are compared:
  reference   = one side, no registered response, still from -50 to 400 ms,
                engaged
  immobile    = one side, still from -50 to 400 ms, engaged (NoGo definition of
                the article)
  not engaged = reference without removing the disengaged trials
Regions: MRN and VISp with 13 neurons in the session (rule), or MRN only.

Usage: python scripts/preparation/test1_inclusion_sensibilite.py
"""

from pathlib import Path

import numpy as np

from selector_or_gain.analysis import steinmetz as sz

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "raw" / "steinmetz" / "9974357"


def main() -> None:
    total = 0
    summary = {}
    for folder in sorted(DATA.glob("nicklab/Subjects/*/*/001/alf")):
        s = sz.load_session(folder)
        total += s.stimulus_times.size
        c = sz.region_counts(s)
        readings = {
            "reference": sz.missed(s),
            "immobile": sz.one_sided(s) & sz.still(s) & s.engaged,
            "not engaged": sz.missed(s, engaged_only=False),
        }
        for regions in ("MRN and VISp", "MRN only"):
            ok = c.get("MRN", 0) >= sz.MIN_UNITS and (
                regions == "MRN only" or c.get("VISp", 0) >= sz.MIN_UNITS
            )
            for name, m in readings.items():
                left = int(np.sum(m & (s.contrast_left > 0)))
                right = int(m.sum()) - left
                if (
                    ok
                    and left + right >= sz.MIN_MISSED
                    and min(left, right) >= sz.MIN_MISSED_PER_SIDE
                ):
                    summary.setdefault((regions, name), []).append(s.animal)
    print("trials in total:", total)
    for (regions, name), animals in sorted(summary.items()):
        print(
            f"{regions:12} {name:11} : {len(animals)} sessions, "
            f"{len(set(animals))} animals"
        )


if __name__ == "__main__":
    main()
