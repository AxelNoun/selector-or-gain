"""Test 6 on DANDI 000458: is the response the models must reproduce there?

Consumes: data/derived/dandi_000458 (see data/download_dandi_000458.py)
Produces: on standard output, one row per session, depth, current and state
          with the standardised global field power of the EEG in each window
          and the number of responding electrodes; then, for each depth, the
          Student intervals on animal means at the highest current.
Assumption: decision 37 of docs/decisions.md. Calibration, not
            discrimination: no verdict between the models is drawn. The
            reference reading is the stimulation of the deep layers at the
            highest current of the session.

Usage: python scripts/test6_claar.py
"""

from pathlib import Path

import numpy as np

from selector_or_gain.analysis import claar
from selector_or_gain.analysis.verdict import direction_verdict

DERIVED = Path(__file__).resolve().parents[1] / "data" / "derived" / "dandi_000458"
STATES = ("awake", "isoflurane")
READINGS = {"all trials": ("running", "still"), "not running": ("still",)}


def measure(stored, depth: str, current: str, state: str, motion: tuple) -> dict | None:
    """Window means of one condition, pooled over the listed kinds of motion."""
    total, trials = 0.0, 0
    for where, label in enumerate(stored["conditions"]):
        its_state, its_current, its_depth, _, its_motion = label.split("|")
        if (its_state, its_current, its_depth) == (state, current, depth):
            if its_motion in motion:
                total = total + stored["sums"][where]
                trials += int(stored["trials"][where])
    if trials == 0:
        return None
    rate = float(stored["rate"])
    response = claar.prepare(total[:, stored["valid"]] / trials, rate)
    power = claar.field_power(response)
    result = {"trials": trials, "electrodes": int(stored["valid"].sum())}
    for name, window in claar.WINDOWS.items():
        result[name] = claar.window_mean(power, rate, window)
        result[f"{name} electrodes"] = claar.responding(response, rate, window)
    return result


def interval(values: list[float], animals: list[str]) -> str:
    try:
        v = direction_verdict(np.array(values), np.array(animals))
    except ValueError:
        return "no interval below three animals"
    low, high = v.intervals["difference"]
    return f"[{low:.2f}, {high:.2f}] over {v.animals} animals"


def row(stem: str, target: str, depth: str, current: str, name: str, m: dict) -> str:
    cells = [stem, target, depth, current, name, m["trials"], m["electrodes"]]
    cells += [f"{m[window]:.2f}" for window in claar.WINDOWS]
    cells.append(" / ".join(str(m[f"{w} electrodes"]) for w in claar.WINDOWS))
    return " | ".join(str(cell) for cell in cells)


def main() -> None:
    files = sorted(DERIVED.glob("sub-*.npz"))
    print(f"{len(files)} sessions read")
    print(
        "session | target | depth | current | state | trials | electrodes | "
        "early | rebound | late | electrodes responding early / rebound / late"
    )
    top: dict[tuple[str, str], list] = {}
    for file in files:
        stored = np.load(file)
        animal = file.stem.split("_")[0]
        labels = [label.split("|") for label in stored["conditions"]]
        for depth in sorted({label[2] for label in labels}):
            here = [label for label in labels if label[2] == depth]
            target = "/".join(sorted({label[3] for label in here}))
            currents = sorted({label[1] for label in here}, key=float)
            for current in currents:
                for reading, motion in READINGS.items():
                    found = {
                        state: measure(stored, depth, current, state, motion)
                        for state in STATES
                    }
                    if current == currents[-1] and all(found.values()):
                        top.setdefault((depth, reading), []).append((animal, found))
                    if reading != "all trials":
                        found = {f"awake, {reading}": found["awake"]}
                    for name, m in found.items():
                        if m is not None:
                            print(row(file.stem, target, depth, current, name, m))

    for (depth, reading), sessions in sorted(top.items()):
        animals = [animal for animal, _ in sessions]
        print(
            f"\n== {depth} stimulation, highest current, awake as {reading}: "
            f"{len(sessions)} sessions, {len(set(animals))} animals =="
        )
        for window in claar.WINDOWS:
            awake = [found["awake"][window] for _, found in sessions]
            asleep = [found["isoflurane"][window] for _, found in sessions]
            change = [a - b for a, b in zip(awake, asleep, strict=True)]
            above = sum(value > claar.THRESHOLD for value in awake)
            under = sum(value > claar.THRESHOLD for value in asleep)
            print(
                f"{window}: sessions above {claar.THRESHOLD:.0f}: awake {above}, "
                f"isoflurane {under}; awake {interval(awake, animals)}; "
                f"isoflurane {interval(asleep, animals)}; "
                f"awake minus isoflurane {interval(change, animals)}"
            )


if __name__ == "__main__":
    main()
