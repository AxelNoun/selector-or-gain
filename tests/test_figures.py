"""Reading of the result files by the figure scripts."""

import sys
from pathlib import Path

import pytest

pytest.importorskip("matplotlib")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import _figures  # noqa: E402

TEXT = """header
== first block: 3 rows ==
MP    1.45  1.00  6
AM minus MP: mean -0.75 h [-1.43, -0.07], bootstrap [-1.53, +0.58]; p = 8e-07

== second block ==
MP    9.00
"""


@pytest.fixture
def results(tmp_path, monkeypatch):
    (tmp_path / "output.txt").write_text(TEXT, encoding="utf-8")
    monkeypatch.setattr(_figures, "RESULTS", tmp_path)
    monkeypatch.setattr(_figures, "ROOT", tmp_path)


def test_a_block_stops_at_the_first_empty_line(results):
    lines = _figures.block("output.txt", "== first block")
    assert len(lines) == 2
    assert _figures.entry(lines, "MP ") == [1.45, 1.0, 6.0]


def test_signs_and_exponents_are_read(results):
    lines = _figures.block("output.txt", "== first block")
    assert _figures.entry(lines, "AM minus MP:") == [
        -0.75,
        -1.43,
        -0.07,
        -1.53,
        0.58,
        8e-07,
    ]


def test_a_missing_file_block_or_line_stops_the_script(results):
    with pytest.raises(SystemExit):
        _figures.block("absent.txt", "== first block")
    with pytest.raises(SystemExit):
        _figures.block("output.txt", "== third block")
    with pytest.raises(SystemExit):
        _figures.entry(_figures.block("output.txt", "== first block"), "PVT")
