"""Coverage of the tegmentum in the IBL Brain-Wide Map under the frozen rules.

Consumes: data/raw/ibl/aggregates and data/raw/ibl/cache
          (see data/download_ibl.py); no spike file is read.
Produces: on standard output, the sessions and animals each inclusion rule of
          predictions/test-1-brainstem-specificity.md keeps, region by region.
Assumption: a well-isolated neuron is a unit that passes the three quality
            metrics of the release (label 1); a region keeps the acronym of the
            Allen atlas, the layers of VISp merged (decision 36).

Usage: python scripts/ibl_inclusion.py
"""

from pathlib import Path

import numpy as np

from selector_or_gain.analysis import ibl

ROOT = Path(__file__).resolve().parents[1] / "data" / "raw" / "ibl"


def count(tables: ibl.Tables, eids) -> str:
    eids = list(eids)
    return f"{len(eids)} / {len({tables.subject[e] for e in eids})}"


def main() -> None:
    tables = ibl.load_tables(ROOT)
    sessions = np.unique(tables.unit_eid)
    trials = {str(eid): tables.session_trials(eid) for eid in sessions}

    print("== trials ==")
    everything = tables.trials
    print("trials of the release:", tables.trial_eid.size)
    print("first movement between 0.08 and 2 s:", int(ibl.analysed(everything).sum()))
    print(
        "same as the column bwm_include of the release:",
        bool(np.array_equal(ibl.analysed(everything), everything["bwm_include"] == 1)),
    )
    print("and detected, first movement at 125 ms or later:",
          int(ibl.detected(everything).sum()))  # fmt: skip
    no_go = (ibl.contrast(everything) > 0) & (everything["choice"] == 0)
    print("stimulus shown and no choice (not analysed here):", int(no_go.sum()))
    unbiased = [
        bool(np.all(t["probabilityLeft"][: ibl.UNBIASED_TRIALS] == 0.5))
        and bool(np.all(t["probabilityLeft"][ibl.UNBIASED_TRIALS :] != 0.5))
        for t in trials.values()
    ]
    print(
        f"sessions whose first {ibl.UNBIASED_TRIALS} trials, and only those, are "
        f"unbiased: {sum(unbiased)} of {len(unbiased)}"
    )

    print("\n== sessions / animals ==")
    print("release:", count(tables, sessions))
    long_enough = [e for e in sessions if trials[e]["choice"].size >= ibl.MIN_TRIALS]
    print(f"at least {ibl.MIN_TRIALS} trials:", count(tables, long_enough))

    header = (
        "region | any unit | a good unit | 5 good units | good units there | "
        "20 over sessions | enough detected trials | detected trials, "
        "median (min to max)"
    )
    print("\n" + header)
    regions = (ibl.TEGMENTUM, *ibl.REPORTED, *ibl.COVERAGE_ONLY, ibl.CONTROL)
    kept = {}
    for region in regions:
        here = tables.unit_region == region
        good = here & (tables.unit_label == ibl.GOOD_LABEL)
        recorded = np.intersect1d(np.unique(tables.unit_eid[here]), long_enough)
        with_good = np.intersect1d(np.unique(tables.unit_eid[good]), long_enough)
        five = [e for e in with_good if (tables.unit_eid[good] == e).sum() >= 5]
        units = int(np.isin(tables.unit_eid[good], five).sum())
        entered = ibl.region_sessions(tables, region)
        entered = {e: rows for e, rows in entered.items() if e in long_enough}
        kept[region] = [e for e in entered if ibl.enough_detected(trials[e])]
        detected = [int(ibl.detected(trials[e]).sum()) for e in kept[region]]
        spread = (
            f"{np.median(detected):.0f} ({min(detected)} to {max(detected)})"
            if detected
            else "none"
        )
        print(
            f"{region} | {count(tables, recorded)} | {count(tables, with_good)} | "
            f"{count(tables, five)} | {units} | {count(tables, entered)} | "
            f"{count(tables, kept[region])} | {spread}"
        )

    tested = {tables.subject[e] for e in kept[ibl.TEGMENTUM]}
    control = {tables.subject[e] for e in kept[ibl.CONTROL]}
    same = set(kept[ibl.TEGMENTUM]) & set(kept[ibl.CONTROL])
    print(
        f"\nanimals with {ibl.TEGMENTUM} and {ibl.CONTROL}: {len(tested & control)}; "
        f"sessions with both: {len(same)}"
    )


if __name__ == "__main__":
    main()
