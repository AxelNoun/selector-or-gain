"""Gate view: two competing streams under model A and model B, on one clock.

Consumes: data/derived/connectivity.npz and data/raw/spine_counts.csv
          (data/README.md).
Produces: in results/, video_gate.mp4 (H.264, 1920 x 1080), video_gate.html (the
          same drawing, one picture per bin, with a timeline; opens in a browser
          without anything installed), video_gate_still.png and video_gate.json
          (every number drawn). Simulation, no data.
Assumption: stream 1 receives 140 pA in V1 and stream 2 receives 135 pA, from
            100 ms to the end. Model A in closed loop, marking of 60 pA; model B
            with a vigilance current of 60 pA. Mean over 50 trials, seed
            20261231, bins of 10 ms. Two of the 40 areas are drawn, V1 and
            9/46d: the picture is a diagram of the models, not an anatomy. Rates
            and currents are state variables of the models, read as they are.
            The drawing is that of neurovisnn (notation of Senk et al. 2022),
            at the commit pinned in pyproject.toml.

Usage: python scripts/video_gate.py
"""

import json
from pathlib import Path

import numpy as np
from neurovisnn.core import render
from neurovisnn.core.conditions import shared_scale
from neurovisnn.core.draw import conditions_svg
from neurovisnn.core.model import Epoch, Network, Population, Projection
from neurovisnn.core.page import write_page
from neurovisnn.core.timeline import Timeline, frame_states

from selector_or_gain.brainstem.ascending import stream_strength
from selector_or_gain.brainstem.loop import model_a_current
from selector_or_gain.brainstem.selector import CompetitiveSelector
from selector_or_gain.brainstem.vigilance import vigilance_current
from selector_or_gain.connectivity import load_connectivity
from selector_or_gain.cortex import Cortex
from selector_or_gain.cortex.model import rescale_spine_count
from selector_or_gain.cortex.spines import load_spine_counts

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
SEED = 20261231
TRIALS = 50
DT = 0.0005  # s
ONSET, END = 0.1, 1.1  # s
STIMULI = (140.0, 135.0)  # pA, stream 1 and stream 2
AMPLITUDE = 60.0  # pA, marking of A and vigilance of B
BIN_MS = 10.0
SIZE = (1920, 1080)
FPS = 30
SLOWDOWN = 40.0  # 1.1 s of simulation in 44 s of video
PAGE_FPS, PAGE_SLOWDOWN = 10, 10.0  # one picture per bin
STREAMS = (1, 2)
# Places of the nodes in one panel, in pixels: one row per stream, the brainstem
# between the sensory and the frontal area and off the line that joins them.
COLUMNS = {"s": 130.0, "v": 370.0, "b": 540.0, "f": 830.0}
ROWS = {1: 450.0, 2: 750.0}
SELECTOR_ROWS = {1: 380.0, 2: 580.0}
VIGILANCE = (690.0, 600.0)


def network(model: str) -> Network:
    populations = [
        *(
            Population(f"s{k}", 1, "stimulator", label=f"{STIMULI[k - 1]:.0f} pA")
            for k in STREAMS
        ),
        *(Population(f"v{k}", 1, "excitatory", label=f"V1 {k}") for k in STREAMS),
        *(Population(f"f{k}", 1, "excitatory", label=f"9/46d {k}") for k in STREAMS),
    ]
    projections = [
        *(Projection(f"s{k}", f"v{k}", sign="excitatory") for k in STREAMS),
        *(Projection(f"v{k}", f"f{k}", sign="excitatory") for k in STREAMS),
    ]
    if model == "A":
        populations += [
            Population(f"b{k}", 1, "generic", label=f"Selector {k}") for k in STREAMS
        ]
        projections += [
            *(Projection(f"v{k}", f"b{k}", sign="excitatory") for k in STREAMS),
            *(Projection(f"b{k}", f"f{k}", sign="excitatory") for k in STREAMS),
            Projection("b1", "b2", sign="inhibitory"),
            Projection("b2", "b1", sign="inhibitory"),
        ]
    else:
        populations.append(Population("b", 1, "stimulator", label="Vigilance"))
        projections += [Projection("b", f"f{k}", sign="excitatory") for k in STREAMS]
    return Network.build(populations, projections, name=f"model-{model}")


def simulate(model: str) -> Timeline:
    """Rates (Hz) and currents (pA) of the drawn nodes, mean over trials, in bins."""
    c = load_connectivity(ROOT / "data/derived/connectivity.npz")
    cortex = Cortex(
        c.areas,
        c.fln,
        c.sln,
        rescale_spine_count(
            load_spine_counts(ROOT / "data/raw/spine_counts.csv", c.areas)
        ),
    )
    n = len(c.areas)
    v1, frontal = cortex.index("V1"), cortex.index("9/46d")
    selector = CompetitiveSelector()
    gain = np.repeat(vigilance_current(c.hierarchy, AMPLITUDE)[None, None, :], 2, 0)
    background = gain if model == "B" else np.zeros((2, 1, n))
    state = cortex.rest(background, duration=3.0).repeat(TRIALS)
    rng = np.random.default_rng(SEED)
    steps, onset = round(END / DT), round(ONSET / DT)
    names = ("stimulus", "v", "f", "sent", "selector")
    seen = {name: np.zeros((steps, 2)) for name in names}
    for k in range(steps):
        ext = np.zeros((2, TRIALS, n))
        if k >= onset:
            for stream, current in enumerate(STIMULI):
                ext[stream, :, v1] += current
            seen["stimulus"][k] = STIMULI
        if model == "A":
            cortical, _ = cortex.currents(state, ext)
            sent = model_a_current(cortical, c.hierarchy, selector, AMPLITUDE)
            strength = stream_strength(cortical, c.hierarchy).T
            seen["selector"][k] = selector.rates(strength).mean(axis=0)
        else:
            sent = np.broadcast_to(gain, ext.shape)
        seen["sent"][k] = sent.max(axis=2).mean(axis=1)
        state = cortex.step(state, ext + sent, DT, rng)
        seen["v"][k] = state.r_e[:, :, v1].mean(axis=1)
        seen["f"][k] = state.r_e[:, :, frontal].mean(axis=1)
    per_bin = round(BIN_MS / 1e3 / DT)
    binned = {
        name: values.reshape(-1, per_bin, 2).mean(axis=1)
        for name, values in seen.items()
    }
    rates, drives = {}, {}
    for stream, k in enumerate(STREAMS):
        rates[f"v{k}"] = binned["v"][:, stream]
        rates[f"f{k}"] = binned["f"][:, stream]
        drives[(f"s{k}", f"v{k}")] = binned["stimulus"][:, stream]
        if model == "A":
            rates[f"b{k}"] = binned["selector"][:, stream]
            drives[(f"b{k}", f"f{k}")] = binned["sent"][:, stream]
        else:
            drives[("b", f"f{k}")] = binned["sent"][:, stream]
    return Timeline(
        step_ms=BIN_MS,
        rates_hz=rates,
        drives=drives,
        epochs=[
            Epoch("before", 0.0, ONSET * 1e3),
            Epoch("stimulus", ONSET * 1e3, END * 1e3),
        ],
        drive_quantity="synaptic_input",
        drive_unit="pA",
    )


def main() -> None:
    models = ("A", "B")
    networks = {model: network(model) for model in models}
    timelines = {model: simulate(model) for model in models}
    for model, timeline in timelines.items():
        if timeline.problems():
            raise SystemExit(f"model {model}: {timeline.problems()}")
    scaled, divisors = shared_scale(timelines, "global")
    half = SIZE[0] / 2
    positions = [
        {
            pid: (x + k * half, y)
            for pid, (x, y) in (
                (
                    pid,
                    VIGILANCE
                    if pid == "b"
                    else (
                        COLUMNS[pid[0]],
                        (SELECTOR_ROWS if pid[0] == "b" else ROWS)[int(pid[1])],
                    ),
                )
                for pid in networks[model].populations
            )
        }
        for k, model in enumerate(models)
    ]
    headings = (
        ("Model A: selector", "the brainstem marks the stream it selects"),
        ("Model B: global gain", "the brainstem sends the same current to both"),
    )
    footer = (
        f"Simulation, not data. Mean of {TRIALS} trials, seed {SEED}. Diagram of the "
        "models: two of the 40 areas are drawn, one row per stream. Node fill: rate; "
        "beads: current of the stimulus and of the brainstem. One scale for both "
        f"panels: {divisors['rate_hz:f1']:.1f} Hz and "
        f"{divisors['drive:s1->v1']:.0f} pA at most."
    )

    def pictures(fps: int, slowdown: float):
        both = zip(
            *(
                frame_states(timelines[m], fps=fps, slowdown=slowdown, scaled=scaled[m])
                for m in models
            ),
            strict=True,
        )
        for states in both:
            yield (
                states[0].t_ms,
                conditions_svg(
                    networks["A"],
                    [
                        (*headings[k], positions[k], states[k])
                        for k in range(len(models))
                    ],
                    networks=[networks[m] for m in models],
                    epochs=timelines["A"].epochs,
                    duration_ms=timelines["A"].duration_ms,
                    title="Two competing streams: what the brainstem sends",
                    subtitle=f"{BIN_MS:g} ms bins - slowed {slowdown:g}x - "
                    f"stimulus from {ONSET * 1e3:g} ms",
                    footer=footer,
                    size=SIZE,
                ),
            )

    RESULTS.mkdir(exist_ok=True)
    page = [svg for _, svg in pictures(PAGE_FPS, PAGE_SLOWDOWN)]
    write_page(
        RESULTS / "video_gate.html",
        page,
        title="Selector or gain: two competing streams (simulation)",
        fps=PAGE_FPS,
    )
    (RESULTS / "video_gate_still.png").write_bytes(render.rasterize(page[-1]))
    render.encode_mp4(
        (render.rasterize(svg) for _, svg in pictures(FPS, SLOWDOWN)),
        RESULTS / "video_gate.mp4",
        fps=FPS,
    )
    numbers = {
        "seed": SEED,
        "trials": TRIALS,
        "bin_ms": BIN_MS,
        "stimuli_pA": STIMULI,
        "amplitude_pA": AMPLITUDE,
        "divisors": divisors,
        "models": {
            model: {
                "rates_hz": {k: np.round(v, 4).tolist() for k, v in t.rates_hz.items()},
                "currents_pA": {
                    "->".join(k): np.round(v, 4).tolist() for k, v in t.drives.items()
                },
            }
            for model, t in timelines.items()
        },
    }
    (RESULTS / "video_gate.json").write_text(json.dumps(numbers, indent=1) + "\n")
    for name in ("mp4", "html", "json"):
        print(Path("results") / f"video_gate.{name}")
    print(Path("results") / "video_gate_still.png")
    for model, t in timelines.items():
        late = slice(-30, None)
        print(
            f"model {model}, last 300 ms: 9/46d "
            f"{t.rates_hz['f1'][late].mean():.1f} and "
            f"{t.rates_hz['f2'][late].mean():.1f} Hz"
        )


if __name__ == "__main__":
    main()
