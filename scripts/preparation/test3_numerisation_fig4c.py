"""Test 3: reading by digitisation of Figure 4C of Minert and Devor (2016),
pentobarbital dose at loss of the righting reflex (LORR).

Consumes: a cropped image of Figure 4C (argument 1), rendered from the PDF of
          the accepted manuscript; the PDF is not modified. The figure has to
          be obtained from the article and is not distributed here.
Produces: a table on standard output.
Assumption: the vertical axis is linear from 0 to 70 mg/kg, with a tick every
            10; the dark green bars are the LORR doses (control, partial
            lesion, bilateral lesion); the error bar is a SEM (label of the
            axis). The reading error is given in mg/kg per pixel; the source
            image is a blurred bitmap.

Usage: python scripts/preparation/test3_numerisation_fig4c.py <image>
       Needs Pillow (13.0.0 when the reading was made), which is not a
       dependency of the package.
"""

import sys

import numpy as np
from PIL import Image

TICKS = np.arange(0, 80, 10)  # mg/kg, from bottom to top
GROUP_SIZES = (35, 12, 17)  # printed under the bars of the figure


def main() -> None:
    im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    grey = (abs(r - g) < 25) & (abs(g - b) < 25) & (r < 190)
    # dark green of the LORR bars
    dark = (g - r > 20) & (g - b > 40) & (g < 175)
    axis = int(np.argmax(grey[:, : im.shape[1] // 2].sum(axis=0)))
    print("column of the vertical axis:", axis)
    marks = grey[:, axis - 9 : axis - 2].sum(axis=1) >= 5
    rows = np.flatnonzero(marks)
    groups = np.split(rows, np.flatnonzero(np.diff(rows) > 3) + 1)
    centres = np.array([grp.mean() for grp in groups])
    print("rows of the ticks:", np.round(centres, 1))
    if len(centres) != len(TICKS):
        raise SystemExit("unexpected number of ticks: reading refused")
    slope, intercept = np.polyfit(centres[::-1], TICKS, 1)
    residual = np.abs(slope * centres[::-1] + intercept - TICKS).max()
    print(
        f"scale: {abs(slope):.4f} mg/kg per pixel; "
        f"largest residual {residual:.2f} mg/kg"
    )
    columns = np.flatnonzero(dark[:, axis + 3 :].sum(axis=0) > 30) + axis + 3
    bars = np.split(columns, np.flatnonzero(np.diff(columns) > 5) + 1)
    bars = [x for x in bars if len(x) > 25]
    print("dark green bars:", [(int(x[0]), int(x[-1])) for x in bars])
    for name, n, x in zip(
        ("control", "partial lesion", "bilateral lesion"),
        GROUP_SIZES,
        bars,
        strict=False,
    ):
        core = dark[:, x[5] : x[-5]]
        top = int(np.flatnonzero(core.mean(axis=1) > 0.8)[0])
        middle = (x[0] + x[-1]) // 2
        stem = np.flatnonzero(grey[:top, middle - 12 : middle + 12].sum(axis=1) >= 1)
        stem = stem[stem > top - 60]
        cap = int(stem[0]) if stem.size else top
        mean = slope * top + intercept
        sem = mean and (slope * cap + intercept) - mean
        print(
            f"{name:18} n={n:2d} : top row {top}, top of error bar row {cap} -> "
            f"mean {mean:.1f} mg/kg, SEM {sem:.1f}, "
            f"standard deviation {sem * np.sqrt(n):.1f}"
        )


if __name__ == "__main__":
    main()
