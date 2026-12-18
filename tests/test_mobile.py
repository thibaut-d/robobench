"""MuJoCo physics tests of the wheeled base, first alone and then carrying the UR10e."""

import xml.etree.ElementTree as ET
from math import atan2, cos, pi, sin

import mujoco as mj
import pytest

from robobench.mj.mobile import Mobile, add_base


def build_base(*, load: str = "-.15 .05 .85", floor: bool = True) -> Mobile:
    root = ET.fromstring("""
    <mujoco>
      <option timestep=".002" integrator="implicitfast" cone="elliptic"/>
      <worldbody>
        <geom type="box" pos="2 0 .25" size=".1 .1 .25"/>
        <geom type="box" pos="0 1.5 .25" size=".1 .1 .25"/>
      </worldbody>
    </mujoco>
    """)
    world, option = root.find("worldbody"), root.find("option")
    assert world is not None and option is not None
    if floor:
        ET.SubElement(world, "geom", type="plane", size="0 0 .1")
    else:
        option.set("gravity", "0 0 0")
    chassis = add_base(root)
    # Eccentric ballast in lieu of the arm. It never touches the floor.
    ET.SubElement(chassis, "geom", type="box", mass="35", pos=load, size=".07 .07 .35", group="1")
    model = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    return Mobile(model, data)


def advance(base: Mobile, steps: int = 5) -> None:
    for _ in range(steps):
        mj.mj_step(base.m, base.d)
        base.tick()


def pose(base: Mobile) -> tuple[float, float, float]:
    rotation = base.d.xmat[base.body].reshape(3, 3)
    x, y, _ = base.d.xpos[base.body]
    return x, y, atan2(rotation[1, 0], rotation[0, 0])


def test_base_stability_and_mount() -> None:
    base = build_base()
    report = base.verify()
    assert report["mass_kg"] == pytest.approx(158)
    assert report["margin_m"] > 0.15
    assert base.d.cam_xpos[base.m.camera("mast").id, 2] == pytest.approx(1.40)
    advance(base, 1000)
    assert base.d.ncon >= 4
    assert pose(base) == pytest.approx((0, 0, 0), abs=1e-4)
    with pytest.raises(RuntimeError, match="stabilité"):
        build_base(load="1.5 0 .85").verify()


def test_lidar_and_drive() -> None:
    base = build_base()
    advance(base, 200)
    scan = base.lidar()
    assert set(scan) == {"ranges", "angle_increment", "max_range"}
    assert scan["angle_increment"] == pytest.approx(pi / 90)
    assert len(scan["ranges"]) == 180
    assert scan["ranges"][::45] == pytest.approx([1.9, 1.4, 8.0, 8.0], abs=0.001)

    def step() -> None:
        advance(base)

    base.drive("move_forward", {"distance": 0.4}, step)
    assert pose(base) == pytest.approx((0.4, 0, 0), abs=0.01)
    assert base.lidar()["ranges"][0] == pytest.approx(1.5, abs=0.01)
    base.drive("rotate", {"angle": 0.6}, step)
    assert pose(base) == pytest.approx((0.4, 0, 0.6), abs=0.02)
    base.drive("move_backward", {"distance": 0.4}, step)
    assert pose(base) == pytest.approx((0.4 - 0.4 * cos(0.6), -0.4 * sin(0.6), 0.6), abs=0.02)
    base.drive("rotate", {"angle": -pi}, step)
    assert pose(base) == pytest.approx(base.odom, abs=0.03)
    assert pose(base)[2] == pytest.approx(0.6 - pi, abs=0.03)
    assert max(map(abs, base.rates())) < 0.001


def test_wheels_need_contact_for_traction() -> None:
    base = build_base(floor=False)
    base.drive("rotate", {"angle": 0.5}, lambda: advance(base))
    # Encoders measure wheel travel, not the pose of the robot.
    assert base.odom[2] == pytest.approx(0.5, abs=0.01)
    assert pose(base) == pytest.approx((0, 0, 0), abs=0.001)


def test_cancellation_brakes_both_wheels() -> None:
    base = build_base()

    def advance_then_abort() -> None:
        advance(base)
        if base.d.time >= 0.5:
            raise InterruptedError

    with pytest.raises(InterruptedError):
        base.drive("move_forward", {"distance": 1.0}, advance_then_abort)
    assert base.d.ctrl[base.motors].tolist() == [0.0, 0.0]
    advance(base, 200)
    assert max(map(abs, base.rates())) < 0.001
    assert 0 < pose(base)[0] < 0.15


@pytest.mark.mujoco
def test_complete_platform_turns_with_stowed_arm() -> None:
    from robobench.mj import Simulator
    from robobench.mj.assets import cache

    if not cache().exists():
        pytest.skip("Lancer uv run robobench assets pour tester la base chargée")
    sim = Simulator("navigation", 12, headless=True)
    try:
        base = sim.mobile
        assert base is not None and base.verify()["margin_m"] > 0.03
        assert pose(base) == pytest.approx((0, 0, 0), abs=0.002)
        assert base.lidar()["ranges"][0] == pytest.approx(1.325, abs=0.002)
        sim.execute("move_forward", {"distance": 0.4}, lambda: False)
        assert pose(base) == pytest.approx((0.4, 0, 0), abs=0.01)
        sim.execute("rotate", {"angle": 0.6}, lambda: False)
        assert pose(base) == pytest.approx((0.4, 0, 0.6), abs=0.03)
        assert pose(base) == pytest.approx(base.odom, abs=0.02)
        assert max(map(abs, base.rates())) < 0.001
        assert sim.arm.stowed() and sim.snapshot()["collisions"] == 0
        sim.execute("rotate", {"angle": -0.6}, lambda: False)
        # A barrier starts at X=1.325 m, the bumper is 0.40 m ahead of the centre.
        with pytest.raises(RuntimeError, match="Contact inattendu"):
            sim.execute("move_forward", {"distance": 1.0}, lambda: False)
        assert base.d.ctrl[base.motors].tolist() == [0.0, 0.0]
        assert pose(base)[0] == pytest.approx(0.925, abs=0.015)
        assert sim.snapshot()["collisions"] >= 1
    finally:
        sim.close()
