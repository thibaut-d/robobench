"""Feedback uses only force and finger position. Flex vertices are private."""

from collections.abc import Callable

import mujoco as mj
import numpy as np

from robobench.api import Data
from robobench.mj.arm import Arm
from robobench.mj.mobile import Mobile
from robobench.mj.sensors import Sensors
from robobench.v3.bedroom import Bedroom

from .scene import build
from .tools import ForceRobot, check


class Rig(Bedroom):
    def __init__(self) -> None:
        self.m = m = mj.MjModel.from_xml_string(build())
        self.d = d = mj.MjData(m)
        self.arm = Arm(m, d)
        self.mobile = Mobile(m, d)
        self.base = self.mobile.body
        self.sensors = Sensors(m, d)
        self.viewer = None
        self.closed = False
        self.monitor = None
        self.items = {}
        self.actions = self.frames = self.collisions = 0
        self.touch = set()
        self.contacts = {}
        self.pads = {m.body(side + "_pad").id: side for side in ("left", "right")}
        self.edges = [m.geom(side + "_pad1").id for side in ("left", "right")]
        self.wheels = {i for i in range(m.nbody) if m.body(i).name.startswith("wheel_")}
        self.floor = m.geom("floor").id
        self.bodies = m.geom_bodyid.tolist()
        self.robot_mask = np.r_[m.body_rootid[m.geom_bodyid] == self.base, False]
        self.last_hit = ""
        self.target = 0.0
        self.forces = np.zeros(2)
        self.filtered = 0.0
        self.peak = 0.0
        self.setpoint = 0.0
        self.loaded = False
        self.step_peak = 0.0
        self.command = 0.0
        self.warming = True
        self.record: Callable[[], None] | None = None
        for _ in range(50):
            self.step()
        self.warming = False
        self.mobile.verify()
        self.samples = []

    @property
    def robot(self) -> ForceRobot:
        return ForceRobot(self)

    @property
    def width(self) -> float:
        u, v = self.edges
        return float(np.linalg.norm(self.d.geom_xpos[u] - self.d.geom_xpos[v]) - 0.008) * 1000

    @property
    def vertices(self) -> np.ndarray:
        return self.d.flexvert_xpos.reshape(5, -1, 3)

    def _contacts(self) -> None:
        raw = self.d.contact
        pairs = raw.geom
        self.contacts = {}
        hits = set()
        self.forces[:] = 0
        wrench = np.zeros(6)
        for j in np.flatnonzero(self.robot_mask[pairs].any(axis=1)):
            a, b = map(int, pairs[j])
            if not self.robot_mask[a]:
                a, b = b, a
            x = self.bodies[a]
            if x in self.wheels and b == self.floor:
                continue
            if b < 0 and x in self.pads:
                obj = int(max(raw.flex[j]))
                side = self.pads[x]
                self.contacts.setdefault(str(obj), set()).add(side)
                mj.mj_contactForce(self.m, self.d, int(j), wrench)
                self.forces[int(side == "right")] += max(0.0, wrench[0])
            else:
                hits.add((a, b))
                self.last_hit = f"{self.m.body(x).name} {a} {b}"
        self.collisions += len(hits - self.touch)
        self.touch = hits
        mean = float(self.forces.mean())
        self.filtered += 0.16 * (mean - self.filtered)
        self.peak = max(mean, self.peak)
        self.step_peak = max(mean, self.step_peak)

    def step(self) -> None:
        self.step_peak = 0.0
        for _ in range(5):
            if self.target:
                # Slow approach near the nominal sample width. After contact,
                # slew the force demand at 4 N/s. No modulus enters this loop.
                if self.loaded and self.filtered < 0.025:
                    self.stop()
                    raise RuntimeError("Perte de la prise")
                if self.filtered > 0.02:
                    self.setpoint += min(0.008, max(-0.008, self.target - self.setpoint))
                    inc = 0.072 * (self.setpoint - self.filtered)
                else:
                    inc = 0.16 if self.command < 54 else 0.027
                self.command = min(255.0, max(0.0, self.command + min(0.16, max(-0.16, inc))))
                self.d.ctrl[self.arm.grip] = self.command
            self.arm.gravity()
            mj.mj_step(self.m, self.d)
            assert self.mobile is not None
            self.mobile.tick()
            self._contacts()
        mj.mj_forward(self.m, self.d)
        if not self.warming:
            self.frames += 1
            if self.record:
                self.record()
        if self.viewer is not None:
            self.viewer.sync()

    def stop(self) -> None:
        self.loaded = False
        self.target = 0.0
        super().stop()

    def force(self) -> Data:
        return dict(
            target_n=self.target,
            left_n=float(self.forces[0]),
            right_n=float(self.forces[1]),
            mean_n=float(self.forces.mean()),
            filtered_n=self.filtered,
        )

    def state(self) -> Data:
        return {**super().state(), "mobile": False, "gripper": self.force(), "width_mm": self.width}

    def execute(self, name: str, args: Data, cancelled: Callable[[], bool]) -> Data:
        check(name, args, "C")
        if name == "get_gripper_force":
            return self.force()
        if name == "get_gripper_width":
            return dict(width_mm=self.width)
        if name == "get_wrist_force_torque":
            return dict(
                force_n=self.d.sensor("tool_force").data.tolist(),
                torque_nm=self.d.sensor("tool_torque").data.tolist(),
            )
        if name == "close_gripper":
            self.command = float(self.d.ctrl[self.arm.grip])
            self.target = float(args["force"])
            self.peak = 0.0
            self.setpoint = max(0.2, self.filtered)
            stable = 0
            before = self.collisions
            for _ in range(650):
                if cancelled():
                    self.stop()
                    raise InterruptedError
                self.step()
                if self.collisions > before:
                    self.stop()
                    raise RuntimeError("Contact inattendu, mouvement interrompu")
                if (
                    min(self.forces) > 0.05
                    and abs(self.filtered - self.target) < 0.07 * self.target
                ):
                    stable += 1
                    if stable >= 24:
                        self.loaded = True
                        return self.state()
                else:
                    stable = 0
            self.stop()
            raise RuntimeError("Serrage non stabilisé")
        if name == "open_gripper":
            self.loaded = False
            self.target = 0.0
        return super().execute(name, args, cancelled)

    def snapshot(self) -> Data:
        s = super().snapshot()
        s["objects"] = {str(i): p.tolist() for i, p in enumerate(self.vertices.mean(axis=1))}
        return s
