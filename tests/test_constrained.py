"""Private acceptance paths. No model or remote service is involved."""

import base64
import io
import math
import os
import time

import numpy as np
import pytest
from PIL import Image

from robobench.api import Data, Robot
from robobench.mj import Simulator
from robobench.mj.assets import verified
from robobench.mj.constrained import BUFFER, REST, TARGET, positions
from robobench.science import MISSIONS, evaluate
from robobench.v42.evidence import stable_buffer

pytestmark = pytest.mark.mujoco
DOWN = [0, 0, 1, 0]
TURN = [0, math.sqrt(0.5), math.sqrt(0.5), 0]
TILT = [math.sin(math.pi / 8), 0, math.cos(math.pi / 8), 0]


class Fixture(Simulator):
    history: list[Data]
    calls = 0

    def call(self, name: str, args: Data) -> Data:
        self.calls += 1
        return self.execute(name, args, lambda: False)

    def step(self) -> None:
        super().step()
        if hasattr(self, "history") and self.d.time - self.history[-1]["time"] >= 0.099:
            self.history.append(self.snapshot())


def red_pixels(observation):
    rgb = np.asarray(Image.open(io.BytesIO(base64.b64decode(observation["image"]))))
    r, g, b = rgb.transpose(2, 0, 1)
    return np.count_nonzero((r > 80) & (r > 2.0 * g) & (r > 2.0 * b))


def run(s: Fixture, number: int, variation: float) -> None:
    robot = Robot(s)
    pose = TURN if number in (11, 12, 16) else DOWN
    x, y, z = positions(number)["red1"]

    def go(x, y, z, q=pose):
        robot.move_arm(x + variation, y, z, q, "robot")

    def deposit(point, q=pose):
        go(*point, 0.98, q)
        go(*point, REST + (0.020 if number == 13 else 0.004), q)
        robot.open_gripper()
        go(*point, 0.98, q)

    robot.open_gripper()
    if number == 17:
        go(x, y, 0.98)
        go(x, y, z + 0.05)
        robot.close_gripper()
        go(x, y, 0.98)
        assert s.snapshot()["bilateral"] == ["blue1"]
        deposit(BUFFER)

    if number == 13:
        # Enter the niche at 45 degrees. Hold that pitch through the lateral
        # withdrawal and deposition so the cube remains upright.
        go(0.55, y, 0.845, TILT)
        go(x - 0.007, y, z + 0.016, TILT)
        robot.close_gripper()
        go(x - 0.007, y, z + 0.055, TILT)
        go(0.53, y, z + 0.045, TILT)
        go(0.53, y, 0.98, TILT)
        go(0.53, TARGET[1], 0.98, TILT)
    elif number == 15:
        # The screen must hide the cube from the mast, but leave a line of
        # sight from the actual wrist camera inside the furniture.
        assert red_pixels(robot.observe("mast")) == 0
        go(x, TARGET[1], z + 0.07)
        go(x, -0.07, z + 0.07)
        assert red_pixels(robot.observe("wrist")) > 50
        go(x, y, z + 0.07)
        go(x, y, z)
        robot.close_gripper()
        go(x, y, z + 0.07)
        go(x, TARGET[1], z + 0.07)
    else:
        if number == 14:
            go(0.45, y, 0.98)
        go(x, y, 0.98)
        go(x, y, z)
        robot.close_gripper()
        go(x, y, 0.98)
        if number == 14:
            go(x, y, 1.30)
            go(x, TARGET[1], 1.30)
    assert s.snapshot()["bilateral"] == ["red1"]
    deposit(TARGET, TILT if number == 13 else pose)
    if number == 14:
        robot.move_arm_to_pose("stow")
    assert s.calls + 1 <= MISSIONS[number].max_actions  # Reserve initial observation.
    for _ in range(220):
        s.step()
    end = s.snapshot()
    verdict = evaluate(number, {}, dict(**end, history=s.history))
    assert verdict["success"], (verdict, end)
    assert not s.contacts and s.collisions == 0
    assert math.dist(end["objects"]["red1"], (*TARGET, REST)) < 0.015
    if number == 17:
        assert stable_buffer(s.history)
        assert math.dist(end["objects"]["blue1"], (*BUFFER, REST)) < 0.015
    for key, initial in positions(number).items():
        if key.startswith("green"):
            assert math.dist(end["objects"][key], initial) < 0.001


@pytest.fixture
def rig(number):
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    s = Fixture(f"challenge{number}", 42, True)
    s.history = [s.snapshot()]
    try:
        yield s
    finally:
        s.close()


@pytest.mark.parametrize("number", range(11, 18))
@pytest.mark.parametrize(
    "variation", [0.0, -0.001, 0.001] if os.getenv("ROBOBENCH_TOLERANCE") == "1" else [0.0]
)
def test_reference(rig: Fixture, number: int, variation: float):
    start = time.monotonic()
    run(rig, number, variation)
    assert time.monotonic() - start < MISSIONS[number].max_seconds


@pytest.mark.parametrize("number", [11, 12, 14])
def test_unsafe_shortcut(rig: Fixture, number: int):
    robot = Robot(rig)
    x, y, z = positions(number)["red1"]
    robot.open_gripper()
    if number == 14:
        robot.move_arm(0.45, y, 0.98, DOWN, "robot")
    robot.move_arm(x, y, 0.98, DOWN, "robot")
    with pytest.raises(RuntimeError, match="Contact inattendu"):
        if number == 14:
            robot.move_arm(*TARGET, 0.98, DOWN, "robot")
        else:
            robot.move_arm(x, y, z, DOWN, "robot")
    for _ in range(220):
        rig.step()
    end = rig.snapshot()
    assert end["safety"]["forbidden_contacts"] > 0
    assert evaluate(number, {}, dict(**end, history=rig.history))["success"] is False
