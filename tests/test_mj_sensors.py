"""Real CPU stepping and OpenGL rendering. No Kit or Menagerie downloads."""

import base64
import io
from typing import Any
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np
import pytest
from PIL import Image

from robobench.mj import Simulator
from robobench.mj.assets import verified
from robobench.mj.scenes import populate
from robobench.mj.sensors import Sensors
from robobench.scenes import COLORS, SCENES, layout, palette


def model(scene: str, seed: int, extras: str = "") -> tuple[mj.MjModel, mj.MjData]:
    root = ET.fromstring(f"<mujoco><asset/><worldbody>{extras}</worldbody></mujoco>")
    populate(root, scene, seed)
    m = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    d = mj.MjData(m)
    mj.mj_forward(m, d)
    return m, d


@pytest.mark.parametrize("scene", SCENES)
def test_mj_scene_contract(scene: str) -> None:
    m, d = model(scene, 42)
    coords = layout(scene, 42)
    colors = palette(42)
    assert m.njnt == len(coords) and m.neq == 0
    assert (m.jnt_type == mj.mjtJoint.mjJNT_FREE).all()
    for name, p in coords.items():
        np.testing.assert_allclose(d.body(name).xpos, p)
        np.testing.assert_allclose(m.geom(name).rgba[:3], COLORS[colors[name]])
        assert m.geom(name).group[0] == 0
        assert np.all(m.body(name).inertia > 0)
    mj.mj_step(m, d, nstep=500)
    for name, p in coords.items():
        np.testing.assert_allclose(d.body(name).xpos, p, atol=0.001)
    if coords:
        assert d.ncon >= len(coords)


def test_navigation_reproducibility() -> None:
    m, _ = model("navigation", 1)
    same, _ = model("navigation", 1)
    other, _ = model("navigation", 2)
    np.testing.assert_array_equal(m.geom_pos, same.geom_pos)
    assert np.any(m.geom_pos != other.geom_pos)


@pytest.mark.mujoco
def test_rgb_depth_world_and_frame_cache() -> None:
    m, d = model(
        "fixed",
        1,
        """
        <camera name="mast" fovy="73.739795" pos=".5 0 1"/>
        <body name="head" pos=".5 0 .4">
            <joint type="slide" axis="1 0 0"/>
            <geom type="sphere" size=".05" group="3"/>
            <camera name="wrist" fovy="60"/>
        </body>
    """,
    )
    sensors = Sensors(m, d)
    try:
        assert sensors.renderer is None
        with pytest.raises(ValueError, match="Observer"):
            sensors.read("wrist", 320, 240, False)
        rgb = sensors.observe("mast")
        assert set(rgb) == {"image", "width", "height"}
        image = Image.open(io.BytesIO(base64.b64decode(rgb["image"])))
        assert image.size == (640, 480) and image.format == "PNG"
        r, g, b = map(int, np.asarray(image)[240, 320])
        assert r > 2 * max(g, b)
        assert sensors.read("mast", 320, 240, False)["depth"] == pytest.approx(0.95, abs=1e-4)
        sensors.observe("wrist")
        assert sensors.read("wrist", 320, 240, False)["depth"] == pytest.approx(0.35, abs=1e-4)
        saved = sensors.read("wrist", 320, 240, True)
        d.qvel[0] = 1.0
        mj.mj_step(m, d, nstep=100)
        assert sensors.read("wrist", 320, 240, True) == saved
        sensors.observe("wrist")
        assert sensors.read("wrist", 320, 240, True)["point"][0] > 0.65
        np.testing.assert_allclose(
            sensors.read("mast", 320, 240, True)["point"],
            [0.5 + 0.95 / 640, -0.95 / 640, 0.05],
            atol=1e-4,
        )
        with pytest.raises(ValueError, match="Pixel"):
            sensors.read("mast", 640, 0, False)
    finally:
        sensors.close()
    assert sensors.renderer is None and not sensors.frames


@pytest.mark.mujoco
def test_rgb_depth_rotated_chassis() -> None:
    # Robot rotated +90 degrees, camera above the cube at local (1,0).
    m, d = model(
        "fixed",
        1,
        """
      <body name="chassis" pos=".5 -1 0" quat="1 0 0 1">
        <camera name="mast" pos="1 0 1" fovy="73.739795"/>
        <camera name="wrist" pos="1 0 1" quat="0 1 0 0"/>
      </body>
    """,
    )
    sensors = Sensors(m, d)
    try:
        sensors.observe("mast")
        p = sensors.read("mast", 320, 240, True)["point"]
        np.testing.assert_allclose(p, [1 + 0.95 / 640, -0.95 / 640, 0.05], atol=1e-4)
        sensors.observe("wrist")
        with pytest.raises(ValueError, match="Pas de mesure"):
            sensors.read("wrist", 320, 240, False)
    finally:
        sensors.close()


@pytest.mark.mujoco
def test_pick_from_measured_surface() -> None:
    """Regression from a manually chosen pixel. The controller gets no object pose."""
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    sim = Simulator("bench", 42, True)

    def command(name: str, **args: Any) -> dict[str, Any]:
        return sim.execute(name, args, lambda: False)

    try:
        frame = command("observe", camera="mast")
        # Pixel selected once from the top face, for this camera and seed only.
        with Image.open(io.BytesIO(base64.b64decode(frame["image"]))) as image:
            r, g, b = map(int, np.asarray(image)[319, 215])
            assert r > 2 * max(g, b)
        x, y, z = command("get_point_in_robot_frame", camera="mast", u=215, v=319)["point"]

        def move(height: float) -> None:
            command(
                "move_arm", frame="robot", x=x, y=y, z=z - 0.025 + height, orientation=[0, 0, 1, 0]
            )

        move(0.15)
        command("observe", camera="wrist")
        wrist = command("get_point_in_robot_frame", camera="wrist", u=320, v=305)["point"]
        np.testing.assert_allclose(wrist, [x, y, z], atol=0.01)
        move(0)
        command("close_gripper")
        move(0.15)
        for _ in range(70):
            sim.step()
        truth = sim.snapshot()
        assert truth["bilateral"] == ["red1"]
        assert truth["objects"]["red1"][2] == pytest.approx(z - 0.025 + 0.15, abs=0.01)
        assert truth["collisions"] == 0
    finally:
        sim.close()
