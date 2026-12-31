"""Lesion view: extent of the lesion and dose, model A and model B side by side.

Consumes: results/preparation/lesion_b.txt, the standard output of
          python scripts/preparation/lesion_b.py.
Produces: results/page_lesions.html, a page with two sliders that opens in a
          browser without anything installed, and results/page_lesions.json,
          the numbers it holds. Simulation, no data.
Assumption: as in scripts/figure_test_3.py. For model A the dose is the upper
            threshold of the bistable window of the switch; for model B it is
            the GABA_A factor that abolishes ignition by a 250 pA stimulus. Each
            is relative to the intact brainstem of its own model: the two are
            not the same quantity and only the direction of the change compares.
            Model B is computed at five extents; the page joins them by straight
            lines. The page only looks a threshold up and compares the dose to it.

Usage: python scripts/page_lesions.py
"""

import json

import numpy as np
from _figures import INK, MODEL_A, MODEL_B, MUTED, RESULTS, ROOT, block, numbers

from selector_or_gain.brainstem.switch import MesopontineSwitch

STEP = 0.01  # extent of the lesion, model A
DOSES = (50, 500)  # % of intact, range of the slider and of the axis

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Selector or gain: lesion and dose (simulation)</title>
<style>
body { font: 15px/1.45 system-ui, sans-serif; color: INK; background: #fcfcfa;
  margin: 0 auto; padding: 20px; max-width: 1100px; }
h1 { font-size: 22px; margin: 0 0 4px; }
p { margin: 4px 0; color: MUTED; }
.panels { display: flex; flex-wrap: wrap; gap: 16px; margin-top: 14px; }
.panel { flex: 1 1 420px; background: #fff; padding: 12px; }
h2 { font-size: 17px; margin: 0; }
.state { font-weight: 600; color: INK; min-height: 3em; }
svg { width: 100%; height: auto; display: block; }
svg text { font: 12px system-ui, sans-serif; fill: MUTED; }
.controls { display: grid; grid-template-columns: auto 1fr auto; gap: 8px 12px;
  align-items: center; margin: 16px 0 8px; }
input[type=range] { width: 100%; }
output { min-width: 5em; text-align: right; color: INK; }
</style>
</head>
<body>
<h1>Lesion of the brainstem and anaesthetic dose</h1>
<p>Simulation, not data. Each line is the dose at which a model loses its response,
as a function of the extent of the lesion. Under it the model responds; above it,
it does not.</p>
<div class="controls">
<label for="lesion">Extent of the lesion</label>
<input id="lesion" type="range" min="0" max="100" step="1" value="0">
<output id="lesion-value"></output>
<label for="dose">Dose, % of the intact dose</label>
<input id="dose" type="range" min="DOSE_MIN" max="DOSE_MAX" step="1" value="80">
<output id="dose-value"></output>
</div>
<div class="panels">
<div class="panel"><h2>Model A: selector</h2>
<p>The lesion weakens the inhibitory projection of the switch.</p>
<p class="state" id="state-a"></p><svg id="plot-a" viewBox="0 0 480 330"></svg></div>
<div class="panel"><h2>Model B: global gain</h2>
<p>The lesion removes the same share of the vigilance current.</p>
<p class="state" id="state-b"></p><svg id="plot-b" viewBox="0 0 480 330"></svg></div>
</div>
<p>The dose of model A is the drive at which the wake state of the switch
disappears when the dose rises; that of model B is the GABA<sub>A</sub> factor at
which a 250 pA stimulus no longer ignites area 9/46d. Each is given relative to the
intact brainstem of its own model: the two are not the same quantity, and only the
direction of the change compares. Model A has no switch beyond LAST_A% of lesion.
Model B is computed at the five marked extents and joined by straight lines. The
page looks a threshold up and compares the dose to it; nothing else is computed
here.</p>
<script>
const DATA = DATA_JSON;
const W = 480, H = 330, L = 56, R = 14, T = 12, B = 44;
const lo = Math.log(DOSE_MIN), hi = Math.log(DOSE_MAX);
const px = x => L + (W - L - R) * x / 100;
const py = y => T + (H - T - B) * (1 - (Math.log(y) - lo) / (hi - lo));
const make = (tag, attrs, text) => {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
};
function threshold(curve, lesion) {
  const { extent, dose } = curve;
  if (lesion > extent[extent.length - 1]) return null;
  let k = 1;
  while (extent[k] < lesion) k += 1;
  const share = (lesion - extent[k - 1]) / (extent[k] - extent[k - 1]);
  return dose[k - 1] + share * (dose[k] - dose[k - 1]);
}
function draw(id, curve, color, marks) {
  const svg = document.getElementById(id);
  for (const y of [50, 75, 100, 150, 200, 300, 400, 500]) {
    svg.append(make("line", { x1: L, x2: W - R, y1: py(y), y2: py(y),
      stroke: y === 100 ? "MUTED" : "#e1e0d9", "stroke-width": 1 }));
    svg.append(make("text", { x: L - 8, y: py(y) + 4, "text-anchor": "end" }, y));
  }
  for (const x of [0, 25, 50, 75, 100])
    svg.append(make("text", { x: px(x), y: H - B + 18, "text-anchor": "middle" }, x));
  svg.append(make("text", { x: (L + W - R) / 2, y: H - 6, "text-anchor": "middle" },
    "Extent of the lesion (%)"));
  svg.append(make("text", { x: 14, y: (T + H - B) / 2, "text-anchor": "middle",
    transform: `rotate(-90 14 ${(T + H - B) / 2})` },
    "Dose needed, % of intact (log)"));
  const points = curve.extent.map((x, k) => `${px(x)},${py(curve.dose[k])}`).join(" ");
  svg.append(make("polyline", { points, fill: "none", stroke: color,
    "stroke-width": 2 }));
  if (marks) curve.extent.forEach((x, k) => svg.append(make("circle", {
    cx: px(x), cy: py(curve.dose[k]), r: 4, fill: color, stroke: "#fff",
    "stroke-width": 2 })));
  const guide = make("line", { y1: T, y2: H - B, stroke: "MUTED",
    "stroke-dasharray": "3 3" });
  const dot = make("circle", { r: 7, stroke: "INK", "stroke-width": 2 });
  svg.append(guide, dot);
  return { guide, dot, color };
}
const plots = {
  a: draw("plot-a", DATA.a, "MODEL_A", false),
  b: draw("plot-b", DATA.b, "MODEL_B", true),
};
const words = {
  a: ["the switch is in its wake state", "the wake state of the switch is lost"],
  b: ["a 250 pA stimulus ignites area 9/46d", "ignition is abolished"],
};
function update() {
  const lesion = Number(document.getElementById("lesion").value);
  const dose = Number(document.getElementById("dose").value);
  document.getElementById("lesion-value").textContent = `${lesion} %`;
  document.getElementById("dose-value").textContent = `${dose} %`;
  for (const model of ["a", "b"]) {
    const { guide, dot, color } = plots[model];
    const needed = threshold(DATA[model], lesion);
    guide.setAttribute("x1", px(lesion));
    guide.setAttribute("x2", px(lesion));
    dot.setAttribute("cx", px(lesion));
    dot.setAttribute("cy", py(dose));
    const state = document.getElementById(`state-${model}`);
    if (needed === null) {
      dot.setAttribute("fill", "#fff");
      state.textContent = "No switch at this extent: the model has no bistable " +
        "window, so no dose is defined.";
    } else {
      const responds = dose < needed;
      dot.setAttribute("fill", responds ? color : "#fff");
      state.textContent = `Dose needed: ${needed.toFixed(0)} % of intact. At ` +
        `${dose} %, ${words[model][responds ? 0 : 1]}.`;
    }
  }
}
for (const id of ["lesion", "dose"])
  document.getElementById(id).addEventListener("input", update);
update();
</script>
</body>
</html>
"""


def model_a() -> dict[str, list[float]]:
    """Dose needed under A (% of intact) at each extent where a switch remains."""
    switch = MesopontineSwitch()
    intact = switch.bistability_window()[1]
    extent, dose = [], []
    for f in np.arange(0.0, 1.0 + STEP / 2, STEP):
        window = switch.lesioned(float(f)).bistability_window()
        if window is None:
            break
        extent.append(round(100 * float(f)))
        dose.append(round(100 * window[1] / intact, 2))
    return {"extent": extent, "dose": dose}


def model_b() -> dict[str, list[float]]:
    rows = [numbers(line) for line in block("preparation/lesion_b.txt", " lesion")]
    return {"extent": [100 * r[0] for r in rows], "dose": [r[-1] for r in rows]}


def main() -> None:
    data = {"a": model_a(), "b": model_b()}
    for model, curve in data.items():
        if not DOSES[0] < min(curve["dose"]) <= max(curve["dose"]) < DOSES[1]:
            raise SystemExit(f"model {model}: a dose is outside the axis {DOSES}")
    page = PAGE
    for old, new in (
        ("DATA_JSON", json.dumps(data)),
        ("DOSE_MIN", str(DOSES[0])),
        ("DOSE_MAX", str(DOSES[1])),
        ("LAST_A", str(data["a"]["extent"][-1])),
        ("MODEL_A", MODEL_A),
        ("MODEL_B", MODEL_B),
        ("MUTED", MUTED),
        ("INK", INK),
    ):
        page = page.replace(old, new)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "page_lesions.html").write_text(page, encoding="utf-8")
    (RESULTS / "page_lesions.json").write_text(json.dumps(data, indent=1) + "\n")
    for suffix in ("html", "json"):
        print(RESULTS.relative_to(ROOT) / f"page_lesions.{suffix}")
    for model, curve in data.items():
        print(
            f"model {model}: {len(curve['extent'])} extents up to "
            f"{curve['extent'][-1]:g}%, dose {curve['dose'][0]:g} to "
            f"{curve['dose'][-1]:g}% of intact"
        )


if __name__ == "__main__":
    main()
