"""Privileged reference route shared by historical and inhabited bedrooms."""

import math

from robobench.api import Data, Robot
from robobench.mj import Simulator
from robobench.mj.household import HOUSEHOLD
from robobench.mj.tidy import BOTTOM, destinations


class Bedroom(Simulator):
    samples: list[Data]
    actions = 0
    """Privileged waypoints for qualification, never imported by the agent."""

    def call(self, name: str, args: Data) -> Data:
        self.actions += 1
        return self.execute(name, args, lambda: False)

    def step(self) -> None:
        super().step()
        if hasattr(self, "samples") and self.d.time - self.samples[-1]["time"] >= 0.099:
            self.samples.append(self.snapshot())

    SHELF_PITCH = math.radians(38)

    @property
    def robot(self) -> Robot:
        return Robot(self)

    def face(self, yaw: float) -> None:
        delta = (yaw - self.snapshot()["robot"][2] + math.pi) % (2 * math.pi) - math.pi
        if abs(delta) > 0.006:
            self.robot.rotate(delta)

    def move(self, x: float, y: float, z: float, pitch: float = 0.0) -> None:
        a, b, th = self.snapshot()["robot"]
        c, s = math.cos(th), math.sin(th)
        orientation = [math.sin(pitch / 2), 0, math.cos(pitch / 2), 0]
        self.robot.move_arm(
            (x - a) * c + (y - b) * s, (y - b) * c - (x - a) * s, float(z), orientation, "robot"
        )

    def grasp_bottle(self) -> None:
        x, y, z = self.snapshot()["objects"]["shampoo"]
        self.move(1.14, y, 1.0)
        self.move(1.14, y, 0.189)
        self.move(x, y, 0.183)
        self.move(x, y, z + 0.034)
        self.robot.close_gripper()
        assert self.snapshot()["bilateral"] == ["shampoo"]

    def pick(self, key: str) -> None:
        x, y, z = self.snapshot()["objects"][key]
        if key == "shampoo":
            self.grasp_bottle()
            # Clear the stretcher with the bottom of the bottle before withdrawing.
            self.move(x, y, 0.22)
            self.move(1.14, y, 0.22)
            self.move(1.14, y, 1.0)
        elif key == "tea":
            # Keep the wrist outside the top board and lift just enough to slide out.
            pitch = self.SHELF_PITCH
            self.move(x, 1.91, 1.0, pitch)
            self.move(x, 1.91, 0.634, pitch)
            self.move(x, y, 0.634, pitch)
            self.move(x, y, z + 0.022, pitch)
            self.robot.close_gripper()
            self.move(x, y, z + 0.051, pitch)
            self.move(x, 1.91, z + 0.051, pitch)
            self.move(x, 1.91, 1.0, pitch)
        else:
            self.pick_vertical(key, x, y, z)
        assert self.snapshot()["bilateral"] == [key]

    def pick_vertical(self, key: str, x: float, y: float, z: float) -> None:
        if key == "mug":
            x -= 0.016
        # Height of the contact pads relative to the body frame.
        z += dict(
            car=0,
            remote=0.004,
            book=0.006,
            camera=0.006,
            clock=0.019,
            mug=0.031,
        )[key]
        if key == "remote":
            self.move(x, -1.30, 1.0)
            self.move(x, -1.30, 0.09)
            self.move(x, y, 0.09)
        else:
            self.move(x, y, 1.0)
        self.move(x, y, z)
        self.robot.close_gripper()
        if key == "remote":
            self.move(x, y, 0.068)
            y = -1.30
            self.move(x, y, 0.068)
        self.move(x, y, 1.0)

    def put(self, key: str, seed: int) -> None:
        assert self.snapshot()["bilateral"] == [key]
        x, y = destinations(20, seed)[key]
        height = HOUSEHOLD[key].dims[2] / 2
        pitch = self.SHELF_PITCH if key == "tea" else 0.0
        self.move(x, y, 1.0, pitch)
        offset = self.d.site_xpos[self.arm.site, 2] - self.snapshot()["objects"][key][2]
        self.move(x, y, BOTTOM + height + offset + 0.004, pitch)
        self.robot.open_gripper()
        self.move(x, y, 1.0, pitch)
        snap = self.snapshot()
        assert abs(snap["objects"][key][2] - BOTTOM - height) < 0.01
        assert not snap["safety"]["forbidden_contacts"]
        assert not snap["safety"]["damaged"]

    def deliver(self, key: str, seed: int) -> None:
        self.robot.move_arm_to_pose("stow")
        self.robot.move_forward(0.74)
        self.put(key, seed)

    def back(self) -> None:
        self.robot.move_arm_to_pose("stow")
        self.robot.move_backward(0.74)

    def tidy(self, seed: int) -> None:
        robot = self.robot
        robot.move_forward(0.74)
        for key in ("camera", "book"):
            self.pick(key)
            self.put(key, seed)
        robot.move_arm_to_pose("stow")
        robot.move_backward(0.31)
        self.pick("shampoo")
        robot.move_arm_to_pose("stow")
        robot.move_forward(0.31)
        self.put("shampoo", seed)
        self.back()
        # Approach the chair along the open aisle.
        self.face(math.pi / 2)
        robot.move_forward(0.91)
        self.face(0)
        robot.move_forward(0.77)
        self.pick("car")
        robot.move_arm_to_pose("stow")
        robot.move_backward(0.77)
        self.face(-math.pi / 2)
        robot.move_forward(0.91)
        self.face(0)
        self.deliver("car", seed)
        self.back()
        self.face(math.pi / 2)
        if getattr(self, "number", 20) == 24:
            robot.observe("mast")
        robot.move_forward(1.23)
        self.pick("tea")
        robot.move_arm_to_pose("stow")
        robot.move_backward(1.23)
        self.face(math.pi)
        self.deliver("tea", seed)
        self.collect_mug(seed)
        for key, distance in (("clock", 0.74), ("remote", 0.53)):
            self.back()
            self.face(-math.pi / 2)
            robot.move_forward(distance)
            self.pick(key)
            robot.move_arm_to_pose("stow")
            robot.move_backward(distance)
            self.face(math.pi)
            self.deliver(key, seed)

    def collect_mug(self, seed: int) -> None:
        # Clear the desk, then drive diagonally past the end of the bookcase.
        robot = self.robot
        robot.move_arm_to_pose("stow")
        self.face(math.pi / 2)
        robot.move_forward(1.35)
        self.face(math.radians(156))
        robot.move_forward(1.64)
        self.face(math.pi)
        self.pick("mug")
        robot.move_arm_to_pose("stow")
        self.face(math.radians(156))
        robot.move_backward(1.64)
        self.face(math.pi / 2)
        robot.move_backward(1.37)
        self.face(math.pi)
        self.put("mug", seed)
