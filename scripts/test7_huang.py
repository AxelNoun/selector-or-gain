"""Test 7 on OpenNeuro ds006623: is the response lost and regained at one dose?

Consumes: data/raw/ds006623 (see data/download_ds006623.py)
Produces: on standard output, one row per participant with the modelled
          concentration of propofol at the loss of the squeeze on instruction
          and at its return, then the Student interval of their difference
          across participants, for the effect site and for the plasma; then
          the same difference with the dose at loss replaced by the target
          concentration the authors list for it.
Assumption: decision 39 of docs/decisions.md. Calibration, not
            discrimination: no verdict between the models is drawn. A
            participant whose response had not returned by the end of the run
            has no dose at return; the concentration at the last volume, above
            which the return did not happen, is printed for them and they
            enter a second reading as a lower bound of the difference.

Usage: python scripts/test7_huang.py
"""

from pathlib import Path

import numpy as np

from selector_or_gain.analysis import huang
from selector_or_gain.analysis.verdict import ALPHA_INTERVAL, direction_verdict

DERIVATIVES = (
    Path(__file__).resolve().parents[1] / "data" / "raw" / "ds006623" / "derivatives"
)
KINDS = {"ESC": "effect site", "PLAS": "plasma"}


def summary(name: str, gap: np.ndarray, who: np.ndarray) -> str:
    low, high = direction_verdict(gap, who).intervals["difference"]
    return (
        f"{name}: mean {gap.mean():+.2f} ug/ml [{low:+.2f}, {high:+.2f}], "
        f"{gap.size} participants, positive in {(gap > 0).sum()}, "
        f"negative in {(gap < 0).sum()}"
    )


def main() -> None:
    found = huang.transitions(DERIVATIVES)
    print(
        f"{len(found)} participants; intervals: Student, "
        f"{100 * (1 - ALPHA_INTERVAL):.2f}%, on participants"
    )
    for kind, label in KINDS.items():
        print(f"\n== {label} concentration of the model, ug/ml ==")
        print(
            "participant  volume_lost  volume_returned  at_loss  at_return  difference"
        )
        who, lost, back, complete = [], [], [], []
        for row in found:
            at_loss = huang.concentration(
                DERIVATIVES, row.participant, huang.LOSS_RUN, kind, row.lost
            )
            at_return = huang.concentration(
                DERIVATIVES, row.participant, huang.RETURN_RUN, kind, row.returned
            )
            who.append(row.participant)
            lost.append(at_loss)
            back.append(at_return)
            complete.append(row.returned is not None)
            volume = row.returned if complete[-1] else "none"
            mark = (
                "" if complete[-1] else "  not returned: at_return is the last volume"
            )
            print(
                f"{row.participant}  {row.lost:5d}  {volume!s:>5}  {at_loss:.2f}  "
                f"{at_return:.2f}  {at_loss - at_return:+.2f}{mark}"
            )
        who, complete = np.array(who), np.array(complete)
        gap = np.array(lost) - np.array(back)
        loss, again = np.array(lost)[complete], np.array(back)[complete]
        print(
            f"returned: at loss {loss.mean():.2f} (s.d. {loss.std(ddof=1):.2f}), "
            f"at return {again.mean():.2f} (s.d. {again.std(ddof=1):.2f}), "
            f"ratio of the means {loss.mean() / again.mean():.2f}"
        )
        print(summary("loss minus return, returned", gap[complete], who[complete]))
        print(summary("same, the others at their lower bound", gap, who))
        if kind == "ESC":
            stated = huang.stated_loss(DERIVATIVES)
            target = np.array([stated[name] for name in who])
            above = int((np.array(lost) > target).sum())
            print(
                f"target listed at loss: mean {target[complete].mean():.2f}; the "
                f"concentration of the series at loss is above it in {above} of "
                f"{who.size} participants"
            )
            listed = (target - np.array(back))[complete]
            print(summary("listed target at loss minus return", listed, who[complete]))


if __name__ == "__main__":
    main()
