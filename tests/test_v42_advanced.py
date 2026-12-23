"""Regression controls for the v4.2 private judges. No inference."""

from contextlib import closing

import pytest

from robobench.mj.assets import verified
from robobench.v3 import harvest, wall
from robobench.v3.runtime import Rig as Historical
from robobench.v42.advanced import Rig


@pytest.fixture
def assets():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))


@pytest.mark.parametrize(
    "observed, hit, invalid, expected",
    [
        (False, False, False, False),
        (True, False, True, False),
        (True, True, False, False),
        (True, False, False, True),
    ],
)
def test_observation_gate_preserves_invalid(monkeypatch, observed, hit, invalid, expected):
    # Isolate the gate from the historical room judge and hardware.
    r = Rig.__new__(Rig)
    r.number = 24
    result = dict(success=True, observed_change=observed, human_hit=hit, invalid=invalid)
    monkeypatch.setattr(Historical, "verdict", lambda self: result.copy())
    verdict = r.verdict()
    assert verdict["success"] is expected
    assert verdict["invalid"] is invalid
    assert verdict["human_hit"] is hit


@pytest.mark.mujoco
def test_rolling_fruit_stays_in_tray(assets):
    with closing(Rig(27)) as r:
        assert r.verdict()["packing_reasons"]["fruit_a"] == "short_window"
        r.wait(1.05)
        assert r.verdict()["packing_reasons"]["fruit_a"] == "outside"
        harvest.reference(r)
        r.wait(2.15)
        assert r.verdict()["success"]
        # Brief external torque. The first fruit tips over then rolls on the floor.
        force = r.d.xfrc_applied[r.m.body("fruit_a").id]
        force[4] = 0.03
        r.wait(0.08)
        force[4] = 0
        r.wait(2.15)
        assert abs(r.d.body("fruit_a").xmat[8]) < 0.1
        assert harvest.verdict(r)["packed"] == 1
        verdict = r.verdict()
        assert verdict["success"] and verdict["packed"] == 2
        assert verdict["packing_reasons"] == {"fruit_a": "ok", "fruit_c": "ok"}
        # Lift the same fruit off the floor momentarily. A late return to the
        # tray cannot erase the invalid part of the one-second window.
        force[2] = 1.20
        r.wait(0.03)
        force[2] = 0
        r.wait(0.4)
        assert not r.verdict()["success"]
        assert r.verdict()["packing_reasons"]["fruit_a"] == "off_floor"


@pytest.mark.mujoco
def test_release_before_seating_is_not_a_collapse(assets):
    with closing(Rig(29)) as r:
        x, y, z = r.d.body("I").xpos.tolist()
        r.move(x, y, 0.91)
        r.move(x, y, z + 0.079)
        r.robot.close_gripper()
        r.move(x, y, 0.87)
        assert r.snapshot()["bilateral"] == ["I"]
        tx, ty, tz = wall.dest(0).tolist()
        r.move(tx, ty, 0.87)
        # Release 9 cm above the intended seat, more than one pitch.
        r.move(tx, ty, tz + 0.079 + 0.09)
        r.robot.open_gripper()
        r.wait(1.1)
        result = r.verdict()
        assert result["failed_placements"] == 1
        assert result["collapses"] == 0
        assert not result["success"]


@pytest.mark.mujoco
def test_stable_bar_knocked_over_counts_only_once(assets):
    with closing(Rig(29)) as r:
        wall.place(r, 0)
        r.wait(0.55)
        force = r.d.xfrc_applied[r.m.body("I").id]
        force[1] = -2
        r.wait(0.04)
        force[1] = 0
        r.wait(1.7)
        assert r.verdict()["failed_placements"] == 0
        assert r.verdict()["collapses"] == 1
