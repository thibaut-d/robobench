"""Privileged physical regression cases. These scripts never generate a model score."""

import math
from collections.abc import Iterator

import pytest

from robobench.api import Data, Robot
from robobench.mj import Simulator
from robobench.mj.assets import verified
from robobench.science import evaluate
from robobench.v42 import early

pytestmark = pytest.mark.mujoco


class Traced(Simulator):
    samples: list[Data]

    def step(self) -> None:
        super().step()
        if hasattr(self, "samples") and self.d.time >= self.samples[-1]["time"] + 0.099:
            self.samples.append(self.snapshot())

    def call(self, name: str, args: Data) -> Data:
        return self.execute(name, args, lambda: False)

    def settle(self) -> None:
        for _ in range(100):
            self.step()

    def move(self, x: float, y: float, z: float) -> None:
        Robot(self).move_arm(x, y, z, [0, 0, 1, 0], "robot")

    def pick(self, name: str) -> None:
        # Privileged fixture coordinates, unavailable to model connectors.
        x, y, z = self.snapshot()["objects"][name]
        a, b, th = self.snapshot()["robot"]
        x, y = (
            math.cos(th) * (x - a) + math.sin(th) * (y - b),
            -math.sin(th) * (x - a) + math.cos(th) * (y - b),
        )
        self.move(x, y, 0.99)
        self.move(x, y, z)
        Robot(self).close_gripper()
        self.move(x, y, 0.99)
        assert name in self.snapshot()["bilateral"]

    def place(self, x: float, y: float, z: float) -> None:
        self.move(x, y, 0.99)
        self.move(x, y, z + 0.004)
        Robot(self).open_gripper()
        self.move(x, y, 0.99)

    def check(self, mission: int) -> None:
        self.settle()
        verdict = evaluate(mission, {}, dict(self.snapshot(), history=self.samples))
        assert verdict["success"], verdict
        if mission in (6, 8):
            standard = early.evaluate(mission, {}, dict(self.snapshot(), history=self.samples))
            assert standard["success"], standard
        assert self.collisions == 0


@pytest.fixture
def rig(request: pytest.FixtureRequest) -> Iterator[Traced]:
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    sim = Traced(request.param, 42, True)
    sim.samples = [sim.snapshot()]
    try:
        yield sim
    finally:
        sim.close()


@pytest.mark.parametrize("rig", ["fixed"], indirect=True)
def test_fixed_grasp_release_and_cancel(rig: Traced) -> None:
    robot = Robot(rig)
    with pytest.raises(ValueError, match="hors portée"):
        rig.move(3, 0, 0.2)
    assert rig.arm.stowed()
    rig.move(0.5, 0, 0.225)
    rig.move(0.5, 0, 0.025)
    robot.close_gripper()
    rig.move(0.5, 0, 0.225)
    rig.settle()
    assert all(
        t["bilateral"] == ["red1"] and t["objects"]["red1"][2] > 0.21 for t in rig.samples[-9:]
    )
    rig.move(0.5, 0.22, 0.225)
    rig.move(0.5, 0.22, 0.035)
    robot.open_gripper()
    rig.move(0.5, 0.22, 0.225)
    rig.settle()
    assert not rig.contacts and rig.collisions == 0
    assert math.dist(rig.snapshot()["objects"]["red1"], [0.5, 0.22, 0.025]) < 0.01
    deadline = rig.d.time + 0.15
    with pytest.raises(InterruptedError):
        rig.execute("move_arm_to_pose", {"name": "home"}, lambda: rig.d.time >= deadline)
    rig.settle()
    assert max(abs(rig.d.qvel[rig.arm.v])) < 0.01


@pytest.mark.parametrize("rig", ["bench"], indirect=True)
def test_stack(rig: Traced) -> None:
    x, y, z = rig.snapshot()["objects"]["green1"]
    for i, k in enumerate(["red1", "blue1"]):
        rig.pick(k)
        if i == 0:
            rig.check(6)
            with pytest.raises(RuntimeError, match="Replier"):
                Robot(rig).move_forward(0.1)
        rig.place(x, y, z + 0.05 * (i + 1))
    rig.check(7)


@pytest.mark.parametrize("rig", ["room"], indirect=True)
def test_carry(rig: Traced) -> None:
    robot = Robot(rig)
    robot.move_forward(0.74)
    rig.pick("red1")
    robot.move_arm_to_pose("stow")
    start = len(rig.samples)
    robot.move_backward(0.74)
    robot.rotate(math.pi)
    robot.move_forward(0.74)
    assert all(t["bilateral"] == ["red1"] for t in rig.samples[start:])
    rig.place(0.7, -0.18, 0.765)
    rig.check(8)


@pytest.mark.parametrize("rig", ["room"], indirect=True)
def test_sort(rig: Traced) -> None:
    Robot(rig).move_forward(0.74)
    for k, y in [("blue1", 0.0), ("green1", 0.45), ("red1", -0.45)]:
        rig.pick(k)
        rig.place(0.88, y, 0.765)
    rig.check(9)
