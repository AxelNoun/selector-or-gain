"""Style and file handling shared by the figure scripts.

One colour per model in every figure: A is blue, B is vermilion. Data are drawn
in ink and grey.
"""

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e1e0d9"
MODEL_A, MODEL_B = "#2a78d6", "#d55e00"
SMALL = 8


def style(ax, grid: str = "y") -> None:
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=SMALL)
    ax.xaxis.label.set_color(INK)
    ax.yaxis.label.set_color(INK)
    ax.xaxis.label.set_size(9)
    ax.yaxis.label.set_size(9)
    ax.title.set_size(10)
    ax.grid(axis=grid, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def interval(ax, x: float, mean: float, low: float, high: float, color: str) -> None:
    """A mean with its interval, as a dot on a bar."""
    ax.plot([x, x], [low, high], color=color, linewidth=2, solid_capstyle="round")
    ax.plot(x, mean, "o", color=color, markersize=7, markeredgecolor="white")


def save(fig, name: str) -> None:
    """Write the figure as a vector PDF and as a PNG beside it."""
    RESULTS.mkdir(exist_ok=True)
    for suffix in ("pdf", "png"):
        fig.savefig(RESULTS / f"{name}.{suffix}", dpi=200)
        print(RESULTS.relative_to(ROOT) / f"{name}.{suffix}")
    plt.close(fig)


def block(name: str, start: str) -> list[str]:
    """Lines of a result file after the line `start`, up to the next empty line."""
    path = RESULTS / name
    if not path.exists():
        raise SystemExit(f"{path.relative_to(ROOT)} is missing: see the header")
    lines, inside = [], False
    for line in path.read_text(encoding="utf-8").splitlines():
        if inside:
            if not line.strip():
                break
            lines.append(line)
        elif line.startswith(start):
            inside = True
    if not inside:
        raise SystemExit(f"{name} has no line starting with {start!r}")
    return lines


def numbers(line: str) -> list[float]:
    """Every number of a line, in order."""
    return [float(x) for x in re.findall(r"[-+]?\d+\.?\d*(?:e-?\d+)?", line)]


def entry(lines: list[str], start: str) -> list[float]:
    """Numbers of the one line that starts with `start`, after that label."""
    found = [line for line in lines if line.startswith(start)]
    if len(found) != 1:
        raise SystemExit(f"{len(found)} lines start with {start!r}, one expected")
    return numbers(found[0][len(start) :])
