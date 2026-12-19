"""MuJoCo owns all physical state. Only the private trace exposes world coordinates."""

from collections.abc import Callable
from math import atan2
from typing import Any

import mujoco as mj
import numpy as np

from robobench.api import Data, validate
from robobench.scenes import CHALLENGES, layout

from .arm import Arm
from .mobile import Mobile
from .model import build
from .safety import Monitor
from .sensors import Sensors


class Simulator:
    def __init__(self, scene: str, seed: int, headless: bool):
        m = self.m = build(scene, seed)
        d = self.d = mj.MjData(m)
        self.arm = Arm(m, d)
        self.mobile = Mobile(m, d) if scene != "fixed" else None
        self.base = self.mobile.body if self.mobile else 0
        self.items = {m.body(name).id: name for name in layout(scene, seed)}
        self.sensors = Sensors(m, d)
        self.viewer: Any = None
        self.closed = False
        self.collisions = 0
        self.touch: set[tuple[int, int]] = set()
        self.pads = {m.body(f"{side}_pad").id: side for side in ("left", "right")}
        self.contacts: dict[str, set[str]] = {}
        self.wheels = {i for i in range(m.nbody) if m.body(i).name.startswith("wheel_")}
        self.floor = m.geom("floor").id
        self.monitor: Monitor | None = None
        for _ in range(50):
            self.step()
        if scene in CHALLENGES:
            self.monitor = Monitor(m, d, self.items, int(scene[9:]), seed)
        if self.mobile:
            self.mobile.verify()
        if not headless:
            from mujoco import viewer

            self.viewer = viewer.launch_passive(m, d)
            self.viewer.opt.geomgroup[3] = 0
            self.viewer.cam.type = mj.mjtCamera.mjCAMERA_FIXED
            self.viewer.cam.fixedcamid = m.camera("overview").id
            self.viewer.sync()

    def is_running(self) -> bool:
        return not self.closed and (self.viewer is None or bool(self.viewer.is_running()))

    def close(self) -> None:
        self.closed = True
        self.sensors.close()
        if self.viewer is not None:
            self.viewer.close()

    def _contacts(self) -> None:
        hits = set()
        self.contacts = {}
        for contact in self.d.contact:
            a, b = contact.geom
            x, y = self.m.geom_bodyid[a], self.m.geom_bodyid[b]
            if x in self.items or x == 0:
                x, y = y, x
                a, b = b, a
            if x == 0 or x in self.items or (x in self.wheels and b == self.floor):
                continue
            if x in self.pads and y in self.items:
                self.contacts.setdefault(self.items[y], set()).add(self.pads[x])
                continue
            hits.add((min(x, y), max(x, y)))
        self.collisions += len(hits - self.touch)
        self.touch = hits
        if self.monitor is not None:
            self.monitor.step(self.m, self.d, self.contacts)

    def step(self) -> None:
        for _ in range(5):
            self.arm.gravity()
            mj.mj_step(self.m, self.d)
            if self.mobile:
                self.mobile.tick()
            self._contacts()
        mj.mj_forward(self.m, self.d)
        if self.viewer is not None:
            self.viewer.sync()

    def snapshot(self) -> Data:
        mat = self.d.xmat[self.base]
        return dict(
            time=float(self.d.time),
            robot=[*self.d.xpos[self.base, :2].tolist(), atan2(mat[3], mat[0])],
            objects={name: self.d.xpos[id].tolist() for id, name in self.items.items()},
            contacts=sorted(self.contacts),
            bilateral=sorted(k for k, v in self.contacts.items() if len(v) == 2),
            collisions=self.collisions,
            **(
                {
                    "safety": self.monitor.snapshot(self.d, self.arm.site),
                    "stowed": self.arm.stowed(),
                }
                if self.monitor
                else {}
            ),
        )

    def disturb(self) -> None:
        body = self.m.body("red1").id
        # Apply an impulse over five physical steps. The cube remains a free body.
        self.d.xfrc_applied[body, 0] = self.m.body_mass[body] * 1.3 / 0.01
        try:
            self.step()
        finally:
            self.d.xfrc_applied[body, 0] = 0

    def stop(self) -> None:
        if self.mobile:
            self.mobile.stop()
        self.arm.stop(holding=any(len(sides) == 2 for sides in self.contacts.values()))

    def state(self) -> Data:
        return dict(
            mobile=bool(self.mobile),
            arm=self.d.qpos[self.arm.q].tolist(),
            finger=float(self.d.joint("right_driver_joint").qpos[0]),
            wheel_rates=self.mobile.rates() if self.mobile else [],
        )

    def execute(self, name: str, args: Data, cancelled: Callable[[], bool]) -> Data:
        validate(name, args, "C")
        mobile = self.mobile
        if name == "stop":
            self.stop()
            return {"status": "stopped"}
        if cancelled():
            raise InterruptedError
        odom = mobile.odom if mobile else np.zeros(3)
        if name == "observe":
            return self.sensors.observe(args["camera"])
        if name in ("get_depth_at_pixel", "get_point_in_robot_frame"):
            return self.sensors.read(
                args["camera"], args["u"], args["v"], name == "get_point_in_robot_frame"
            )
        if name == "get_odometry":
            return dict(zip(("x", "y", "yaw"), odom.tolist(), strict=True))
        if name == "get_robot_state":
            return self.state()
        if name == "get_lidar":
            if not mobile:
                raise ValueError("Base fixe")
            return mobile.lidar()
        driving = name in ("move_forward", "move_backward", "rotate")
        before = self.collisions
        room = self.monitor if self.monitor and self.monitor.number == 20 else None
        forbidden_before = room.forbidden if room else 0

        def guard() -> None:
            if cancelled() or not self.is_running():
                raise InterruptedError
            if self.collisions > before or (room and room.forbidden > forbidden_before):
                raise RuntimeError("Contact inattendu, mouvement interrompu")
            if mobile:
                if driving and not self.arm.stowed():
                    raise RuntimeError("Replier le bras avant déplacement")
                if not driving:
                    speed = self.d.joint("base_free").qvel
                    if (
                        np.max(np.abs(mobile.rates())) > 0.12
                        or np.linalg.norm(speed[:3]) > 0.05
                        or np.linalg.norm(speed[3:]) > 0.15
                    ):
                        raise RuntimeError("Base en mouvement")

        def advance() -> None:
            guard()
            self.step()
            guard()
            if mobile and not driving:
                mobile.verify()

        try:
            guard()
            if driving:
                if not mobile:
                    raise ValueError("Base fixe")
                mobile.drive(name, args, advance)
            else:
                self.arm.execute(name, args, self.base, odom, advance)
            return self.state()
        except BaseException:
            self.stop()
            raise
