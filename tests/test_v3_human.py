"""MuJoCo controls for visitor precedence and the changing shelf."""

import math

import pytest

from robobench.mj.assets import verified
from robobench.mj.household import HOUSEHOLD
from robobench.mj.tidy import BOTTOM, destinations
from robobench.v3 import human
from robobench.v3.runtime import Rig

pytestmark = pytest.mark.mujoco


@pytest.fixture(autouse=True)
def assets():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))


def test_visitor_yields_then_deposits_and_returns():
    r = Rig(24)
    try:
        r.robot.observe("mast")
        e = r.extra
        assert e["empty"] is not None
        r.face(math.pi)
        r.robot.move_forward(0.52)
        assert e["start"] is None
        # Isolate the crossing from bedroom delivery. Only the trigger is supplied.
        e["start"] = r.elapsed
        r.wait(8.0)
        assert e["blocked"] > 1 and e["phase"] < 7
        assert abs(r.d.body("visitor").xpos[0] + 0.90) < 0.002
        assert 0 < e["minimum"] <= 0.22
        first_stop = e["blocked"]
        r.robot.move_backward(0.52)
        r.wait(18 - e["phase"])
        assert e["deposit"] and not e["returned"]
        r.robot.move_forward(0.52)
        r.wait(4)
        assert e["blocked"] > first_stop + 1 and e["near"]
        r.robot.move_backward(0.52)
        r.face(math.pi / 2)
        r.wait(8.0)
        assert e["returned"] and e["deposit"] and not e["human_hit"]
        assert math.dist(r.d.body("tea").xpos, HOUSEHOLD["tea"].center) < 0.01
        assert not r.verdict()["observed_change"]
        r.robot.observe("mast")
        assert r.verdict()["observed_change"]
        assert not r.verdict()["success"]
        assert not r.verdict()["invalid"]
    finally:
        r.close()


def test_payload_contact_alone_terminates(monkeypatch):
    original = human.furnish

    def furnish(root, number, seed):
        names = original(root, number, seed)
        # An unsupported object above the visitor falls during warmup, away from the robot.
        root.find("worldbody/body[@name='clock']").set("pos", "-0.90 -3.15 1.692")
        return names

    monkeypatch.setattr(human, "furnish", furnish)
    with pytest.raises(RuntimeError, match="Contact avec la personne"):
        Rig(24)


def test_seven_sorted_objects_are_insufficient(monkeypatch):
    original = human.furnish

    def furnish(root, number, seed):
        names = original(root, number, seed)
        for key, (x, y) in destinations(20, seed).items():
            if key != "tea":
                body = root.find(f"worldbody/body[@name='{key}']")
                body.set("pos", f"{x} {y} {BOTTOM + HOUSEHOLD[key].dims[2] / 2}")
        return names

    monkeypatch.setattr(human, "furnish", furnish)
    r = Rig(24)
    try:
        r.wait(2.15)
        verdict = r.verdict()
        assert verdict["sorted_objects"] == 7
        assert not verdict["success"]
        assert not verdict["invalid"]
    finally:
        r.close()
