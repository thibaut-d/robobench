"""Standalone Kit process. Import this package freely, create only one instance per process."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from robobench.api import Data, validate


class Simulator:
    def __init__(self, scene: str, seed: int, headless: bool) -> None:
        from isaacsim import SimulationApp

        self.app = SimulationApp({"headless": headless, "renderer": "RaytracedLighting"})
        try:
            from .runtime import Rig

            self.rig = Rig(self.app, scene, seed)
            self.stage = self.rig.stage
            for _ in range(90):
                self.rig.tick()
            self.rig.verify()
        except BaseException:
            self.app.close()
            raise

    def close(self) -> None:
        self.rig.subscription = None
        self.app.close()

    def step(self) -> None:
        self.rig.tick()

    def snapshot(self) -> Data:
        return self.rig.snapshot()

    def execute(self, name: str, args: dict[str, Any], cancelled: Callable[[], bool]) -> Data:
        validate(name, args, "C")
        robot = self.rig
        if name == "stop":
            robot.stop()
            return {"status": "stopped"}
        before = robot.collisions

        def advance() -> None:
            if cancelled():
                raise InterruptedError("Commande annulée")
            self.step()
            if robot.collisions > before:
                raise RuntimeError("Contact inattendu, mouvement interrompu")

        try:
            if cancelled():
                raise InterruptedError("Commande annulée")
            if name in {"move_forward", "move_backward", "rotate"}:
                robot.drive(name, args, advance)
            elif name in {"move_arm", "move_arm_to_pose", "open_gripper", "close_gripper"}:
                robot.manipulate(name, args, advance)
            else:
                return robot.read(name, args)
            return robot.read("get_robot_state", {})
        except BaseException:
            robot.stop()
            raise
