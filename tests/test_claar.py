import numpy as np
import pytest

from selector_or_gain.analysis import claar

RATE = 1000.0
SAMPLES = 4000


def segment(seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.normal(scale=1e-6, size=(SAMPLES, 8)) + 5e-5


def test_prepare_refers_each_electrode_to_its_baseline_and_blanks_the_artifact():
    raw = segment()
    raw[2000:2002] += 1.0
    response = claar.prepare(raw.copy(), RATE)
    assert np.allclose(response[:2000].mean(axis=0), 0.0, atol=1e-12)
    assert np.array_equal(response[2000:2002], response[1998:2000])
    assert np.abs(response).max() < 1e-4


def test_field_power_is_standardised_on_the_baseline():
    power = claar.field_power(claar.prepare(segment(), RATE))
    assert power[:2000].mean() == pytest.approx(0.0, abs=1e-9)
    assert power[:2000].std() == pytest.approx(1.0)


def test_a_late_deflection_on_some_electrodes_is_seen_only_in_its_window():
    raw = segment(1)
    t = claar.times(SAMPLES, RATE)
    raw[(t >= 0.25) & (t < 0.45), :3] += 2e-5
    response = claar.prepare(raw, RATE)
    power = claar.field_power(response)
    assert claar.window_mean(power, RATE, claar.WINDOWS["late"]) > claar.THRESHOLD
    assert abs(claar.window_mean(power, RATE, claar.WINDOWS["early"])) < 1.0
    assert claar.responding(response, RATE, claar.WINDOWS["late"]) == 3
    assert claar.responding(response, RATE, claar.WINDOWS["early"]) == 0


def test_times_put_the_pulse_at_the_middle_sample():
    t = claar.times(SAMPLES, RATE)
    assert t[SAMPLES // 2] == 0.0
    assert t[0] == -2.0
