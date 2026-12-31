"""The curve of model A drawn by the lesion page is that of the prediction file."""

import sys
from pathlib import Path

import pytest

pytest.importorskip("matplotlib")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import page_lesions  # noqa: E402


def test_the_dose_of_model_a_rises_until_the_switch_is_abolished():
    curve = page_lesions.model_a()
    dose = dict(zip(curve["extent"], curve["dose"], strict=True))
    assert dose[0] == 100.0
    assert curve["dose"] == sorted(curve["dose"])
    # predictions/test-3-switch-lesion.md: 389% at 90%, no switch from 94.53%.
    assert round(dose[90]) == 389
    assert curve["extent"][-1] == 94
