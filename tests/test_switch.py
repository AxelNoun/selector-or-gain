import numpy as np
import pytest

from selector_or_gain.brainstem.switch import (
    MesopontineSwitch,
    SwitchParameters,
    SwitchState,
)

PUBLISHED_LOW = 1.45  # mV, Skeldon et al. (2014), Methods
PUBLISHED_HIGH = 2.46


def test_published_bifurcation_points():
    low, high = MesopontineSwitch().bistability_window()
    assert low == pytest.approx(PUBLISHED_LOW, abs=0.005)
    assert high == pytest.approx(PUBLISHED_HIGH, abs=0.005)


def test_published_bounds_on_the_drive_to_the_wake_population():
    """Legend of Figure 9: the cycle vanishes below 0.4 mV and above 200 mV."""
    switch = MesopontineSwitch()
    assert not switch.is_bistable(0.3)
    assert switch.is_bistable(0.4)
    assert switch.is_bistable(150.0)
    assert not switch.is_bistable(200.0)


WAKE_START = SwitchState(np.array(-20.0), np.array(1.0))
SLEEP_START = SwitchState(np.array(20.0), np.array(-10.0))


def test_the_two_states_coexist_inside_the_window():
    """Bistability itself: at one drive, the outcome depends on the history.

    This is checked directly rather than by sweeping, because near either fold
    the escape time diverges and a sweep would report a late threshold.
    """
    switch = MesopontineSwitch()
    low, high = switch.bistability_window()
    middle = 0.5 * (low + high)
    from_wake = switch.settle(middle, state=WAKE_START, duration=4000.0, dt=0.02)
    from_sleep = switch.settle(middle, state=SLEEP_START, duration=4000.0, dt=0.02)
    assert bool(switch.is_awake(from_wake))
    assert not bool(switch.is_awake(from_sleep))
    # The two branches are far apart, not two readings of one state.
    assert abs(float(from_wake.v_v) - float(from_sleep.v_v)) > 5.0


def test_the_switch_follows_the_computed_thresholds():
    """Wake survives below D_v^+ and cannot survive above it; sleep mirrors it."""
    switch = MesopontineSwitch()
    low, high = switch.bistability_window()
    assert bool(
        switch.is_awake(
            switch.settle(high - 0.06, state=WAKE_START, duration=4000.0, dt=0.02)
        )
    )
    assert not bool(
        switch.is_awake(
            switch.settle(high + 0.14, state=WAKE_START, duration=4000.0, dt=0.02)
        )
    )
    assert not bool(
        switch.is_awake(
            switch.settle(low + 0.06, state=SLEEP_START, duration=4000.0, dt=0.02)
        )
    )
    assert bool(
        switch.is_awake(
            switch.settle(low - 0.14, state=SLEEP_START, duration=4000.0, dt=0.02)
        )
    )


def test_the_transition_slows_down_near_the_threshold():
    """Critical slowing down, the signature of a saddle-node bifurcation.

    Measured escape times from the wake branch: 1701 s at 0.0065 mV past the
    fold, 242 s at 0.137 mV, 34 s at 1.54 mV, against a membrane time constant
    of 10 s. The test asserts the ordering, which is what the mechanism implies.
    """
    switch = MesopontineSwitch()
    high = switch.bistability_window()[1]
    dt = 0.02
    times = []
    for drive in (high + 0.02, high + 0.14, high + 1.54):
        state = WAKE_START.copy()
        state = switch.settle(high - 0.06, state=state, duration=2000.0, dt=dt)
        elapsed = None
        for i in range(round(4000.0 / dt)):
            state = switch.step(state, drive, dt)
            if not switch.is_awake(state):
                elapsed = (i + 1) * dt
                break
        assert elapsed is not None, f"no transition at {drive}"
        times.append(elapsed)
    assert times == sorted(times, reverse=True)
    assert times[0] > 10.0 * switch.parameters.tau_v


def test_a_lesion_raises_the_dose_needed_to_switch():
    """Monotone in the lesioned share, and 143.8% of the intact value at 30%."""
    switch = MesopontineSwitch()
    intact = switch.bistability_window()[1]
    highs = [
        switch.lesioned(f).bistability_window()[1] for f in (0.0, 0.1, 0.3, 0.5, 0.7)
    ]
    assert highs == sorted(highs)
    assert highs[0] == pytest.approx(intact)
    assert highs[2] / intact == pytest.approx(1.438, abs=0.002)


def test_the_lesion_only_acts_through_the_product():
    """Halving nu_mv and halving q_max give the same thresholds."""
    switch = MesopontineSwitch()
    by_coupling = switch.lesioned(0.5).bistability_window()
    p = switch.parameters
    by_rate = MesopontineSwitch(
        SwitchParameters(q_max=p.q_max * 0.5, nu_vm=p.nu_vm * 2.0)
    ).bistability_window()
    # nu_vm is scaled the other way so the drive stays in the same units.
    assert by_coupling[0] == pytest.approx(by_rate[0], abs=1e-9)
    assert by_coupling[1] == pytest.approx(by_rate[1], abs=1e-9)


def test_the_switch_survives_a_partial_lesion():
    """Bistability holds until 94.5% of the projection is gone.

    Located by bisection over wide bounds; at 92.75% the upper threshold has
    already reached 433% of its intact value while the switch still works. The
    model therefore shifts the dose over a wide range of lesion sizes before
    losing the switch at all, which is the behaviour model A needs.
    """
    switch = MesopontineSwitch()
    assert switch.lesioned(0.94).bistability_window() is not None
    assert switch.lesioned(0.95).bistability_window() is None
    wide = switch.lesioned(0.95).saddle_nodes(bounds=(-2000.0, 400.0), points=2_000_001)
    assert wide.size < 2  # not merely outside the default bounds


def test_abolishing_the_inhibition_abolishes_the_switch():
    assert MesopontineSwitch().lesioned(1.0).bistability_window() is None


def test_the_drive_inverts_the_equilibrium():
    """On a stable branch, drive_at recovers the drive that was applied.

    The equilibrium curve folds back on itself, so a potential taken anywhere on
    it may be unstable; the test therefore starts from a settled state rather
    than from an arbitrary potential.
    """
    switch = MesopontineSwitch()
    for drive in (0.0, 1.0, 3.0, 5.0):
        settled = switch.settle(drive, duration=900.0, dt=0.01)
        assert float(switch.drive_at(settled.v_v)) == pytest.approx(drive, abs=1e-3)


def test_the_populations_act_on_several_trials_at_once():
    switch = MesopontineSwitch()
    drives = np.array([0.0, 4.0])
    state = switch.settle(drives, duration=300.0, dt=0.05)
    assert state.v_v.shape == (2,)
    assert switch.is_awake(state).tolist() == [True, False]


def test_limits():
    switch = MesopontineSwitch()
    assert float(switch.firing_rate(-1e4)) == pytest.approx(0.0, abs=1e-12)
    assert float(switch.firing_rate(1e4)) == pytest.approx(switch.parameters.q_max)
    assert float(switch.firing_slope(-1e4)) == pytest.approx(0.0)
    with pytest.raises(ValueError, match="fraction"):
        switch.lesioned(1.5)
    with pytest.raises(ValueError, match="fraction"):
        switch.lesioned(-0.1)
    with pytest.raises(ValueError, match="dt"):
        switch.step(SwitchState(np.array(0.0), np.array(0.0)), 0.0, 0.0)
    with pytest.raises(ValueError, match="duration"):
        switch.settle(0.0, duration=0.0)
    with pytest.raises(ValueError, match="bounds"):
        switch.saddle_nodes(bounds=(1.0, 1.0))
    with pytest.raises(ValueError, match="sigma"):
        SwitchParameters(sigma=0.0)
    with pytest.raises(ValueError, match="q_max"):
        SwitchParameters(q_max=0.0)
    with pytest.raises(ValueError, match="time constants"):
        SwitchParameters(tau_v=0.0)
    with pytest.raises(ValueError, match="positive"):
        SwitchParameters(nu_mv=-1.0)
