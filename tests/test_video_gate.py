"""The two diagrams of the gate view are networks the drawing tool accepts."""

import sys
from pathlib import Path

import pytest

pytest.importorskip("neurovisnn")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import video_gate  # noqa: E402


@pytest.mark.parametrize("model", ["A", "B"])
def test_the_diagram_of_a_model_is_a_valid_network(model):
    assert video_gate.network(model).problems() == []


def test_the_models_differ_only_by_the_brainstem():
    a, b = video_gate.network("A"), video_gate.network("B")
    cortex = {pid for pid in a.populations if pid[0] != "b"}
    assert cortex == {pid for pid in b.populations if pid[0] != "b"}
    within = {p.key for p in a.projections if {p.source[0], p.target[0]} <= set("svf")}
    assert within == {
        p.key for p in b.projections if {p.source[0], p.target[0]} <= set("svf")
    }
    assert [p.key for p in b.projections if p.source == "b"] == [
        ("b", "f1"),
        ("b", "f2"),
    ]
