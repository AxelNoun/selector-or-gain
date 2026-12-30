"""Bidirectional sweep of the flip-flop: does the hysteresis loop recover the two
computed thresholds?

Consumes: nothing, apart from the module selector_or_gain.brainstem.switch.
Produces: a table on standard output: the drive at which the state flips going
          up and then going down, for several plateau durations and two
          integration steps.
Assumption: if the plateaus are long enough, the rise must flip at the first
            level beyond Dv+ and the descent at the first level below Dv-.
            Plateaus that are too short report a threshold that is too high,
            the exit time diverging near a saddle-node bifurcation.

Output observed on 2026-12-22: with 1500 s per plateau and a step of 0.02 mV,
rise at 2.48 mV and descent at 1.44 mV, that is the first two levels beyond
Dv+ = 2.4635 and below Dv- = 1.4503. Neither 6000 s per plateau nor an
integration step ten times finer changes this result. At 300 s per plateau, the
rise is reported at 2.52 mV, too high by 0.04 mV.

Usage: python scripts/preparation/balayage_bascule.py
       Takes about ten minutes.
"""

import numpy as np

from selector_or_gain.brainstem.switch import MesopontineSwitch

DRIVE_STEP = 0.02  # mV
DRIVE_MAX = 3.50  # mV

s = MesopontineSwitch()
low, high = s.bistability_window()
print(f"Dv- = {low:.4f}   Dv+ = {high:.4f} mV\n")
print(f"{'duration/step':>13} {'dt':>7} {'upward (mV)':>12} {'downward (mV)':>14}")
for duration, dt in ((300.0, 0.05), (1500.0, 0.05), (6000.0, 0.05), (1500.0, 0.005)):
    levels = np.arange(0.0, DRIVE_MAX + DRIVE_STEP / 2, DRIVE_STEP)
    st = s.settle(0.0, duration=duration, dt=dt)
    assert bool(s.is_awake(st)), "start not awake"
    upward = None
    for d in levels:
        st = s.settle(d, state=st, duration=duration, dt=dt)
        if not s.is_awake(st):
            upward = d
            break
    downward = None
    for d in levels[::-1]:
        st = s.settle(d, state=st, duration=duration, dt=dt)
        if s.is_awake(st):
            downward = d
            break
    print(f"{duration:>13.0f} {dt:>7} {upward:>12.2f} {downward:>14.2f}")
