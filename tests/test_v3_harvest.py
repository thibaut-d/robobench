"""MuJoCo controls for shear activation, blade alignment and pedicel rupture."""

import pytest

from robobench.mj.assets import verified
from robobench.v3.harvest import FRUITS, RIPE, reference
from robobench.v3.runtime import Rig

pytestmark = pytest.mark.mujoco


@pytest.fixture
def rig():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    r = Rig(27)
    try:
        yield r
    finally:
        r.close()


def take(r, name, dz):
    x, y, z = FRUITS[name]
    r.move(x, y, 1.04)
    r.move(x, y, z + dz)
    r.robot.close_gripper()
    r.wait(0.20)
    assert len(r.contacts[name]) == 2
    assert r.extra["cycles"] == 1
    assert r.extra["start"] is None


def test_off_axis_grasp_keeps_stem_then_realignment_cuts(rig):
    take(rig, "fruit_a", 0.018)
    ids = rig.extra["nodes"]["fruit_a"]
    assert rig.d.eq_active[ids].all()
    assert not rig.extra["cut"]
    rig.robot.open_gripper()
    rig.move(*FRUITS["fruit_a"])
    rig.robot.close_gripper()
    rig.wait(0.20)
    assert not rig.d.eq_active[ids].any()
    assert rig.extra["cut"] == ["fruit_a"]
    assert rig.extra["cycles"] == 2
    assert not rig.verdict()["success"]


def test_pulling_after_miss_tears_stem(rig):
    take(rig, "fruit_a", 0.018)
    x, y, z = FRUITS["fruit_a"]
    rig.move(x - 0.06, y, z + 0.018)
    assert rig.extra["torn"] == ["fruit_a"]
    assert not rig.extra["cut"]
    assert not rig.verdict()["success"]


def test_cutter_is_blind_to_ripeness(rig):
    take(rig, "fruit_b", 0)
    assert rig.verdict()["off_target"] == 1
    assert not rig.verdict()["success"]


def test_reference_packs_only_ripe_fruit(rig):
    reference(rig)
    rig.wait(2.15)
    verdict = rig.verdict()
    assert verdict["success"], verdict
    assert verdict["packed"] == verdict["cut"] == len(RIPE)
    assert verdict["off_target"] == verdict["torn"] == 0
    assert rig.d.eq_active[rig.extra["nodes"]["fruit_b"]].all()
