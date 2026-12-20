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
    # External test disturbance. The fruit slides to the rim without falling.
    force = rig.d.xfrc_applied[rig.m.body("fruit_a").id]
    force[0] = 2.0
    rig.wait(0.05)
    force[0] = 0
    rig.wait(1.7)
    result = rig.verdict()
    assert result["rim_contact"] and not result["plant_hit"]
    assert result["success"] and not result["dropped"]


def test_dropped_fruit_in_tray_is_still_a_drop(rig):
    from robobench.v3.harvest import TRAY_X

    take(rig, "fruit_a", 0)
    _, y, z = FRUITS["fruit_a"]
    rig.move(TRAY_X, y, z)
    rig.robot.open_gripper()
    rig.wait(2.15)
    verdict = rig.verdict()
    assert not rig.collisions and verdict["packed"] == 1
    assert verdict["dropped"] and not verdict["success"]


def test_harvest_through_isolated_public_api(tmp_path):
    """Fixed targets from the fixture, no live pose feedback or simulator wait call."""
    from robobench.benchmark import score
    from robobench.launch import session
    from robobench.v3.catalog import details
    from robobench.v3.harvest import REST_Z, TRAY_X

    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    task, meta = details(27, 42, "mujoco", "v3")
    cfg = dict(
        **meta,
        scene=task.scene,
        seed=42,
        experiment=True,
        port=0,
        level="C",
        engine="mujoco",
        headless=True,
        max_seconds=task.max_seconds,
    )
    with session(None, tmp_path, cfg) as robot:

        def move(x, y, z):
            robot.move_arm(x, y, z, [0, 0, 1, 0], "robot")

        assert robot.observe("mast")["image"]
        for key in RIPE:
            x, y, z = FRUITS[key]
            move(x, y, 1.04)
            move(x, y, z)
            view = robot.observe("wrist")
            assert set(view) == {"image", "width", "height"}
            pixel = ("wrist", view["width"] // 2, view["height"] // 2)
            assert robot.get_depth_at_pixel(*pixel)["depth"] > 0
            assert len(robot.get_point_in_robot_frame(*pixel)["point"]) == 3
            robot.close_gripper()
            move(TRAY_X, y, z)
            move(TRAY_X, y * 0.65, REST_Z + 0.004)
            robot.open_gripper()
            move(TRAY_X, y * 0.65, 1.04)
    result = score(tmp_path, dict(**meta, mission=27, seed=42, answer={}, status="finished"))
    assert result["success"] and result["metrics"]["packed"] == 2, result
