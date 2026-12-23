"""Local pilot. The command clock deliberately excludes client thinking time."""

from collections.abc import Callable
from math import asin, degrees
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from robobench.api import Data
from robobench.mj.arm import Arm
from robobench.mj.mobile import Mobile
from robobench.mj.sensors import Sensors
from robobench.sorting import line
from robobench.sorting.runtime import Rig as Base
from robobench.sorting.scene import BINS, CONTROL, KEYS

from . import MISSION, scene
from .score import grade
from .tools import Robot, check


def drive(r: "Rig") -> None:
    r.belt.advance()
    if r.target:
        if r.loaded and r.filtered < 0.025:
            r.stop()
            raise RuntimeError("Perte de la prise")
        if r.filtered > 0.02:
            r.setpoint += min(0.008, max(-0.008, r.target - r.setpoint))
            inc = 0.072 * (r.setpoint - r.filtered)
        else:
            inc = 0.16 if r.command < 54 or r.command > 95 else 0.027
        r.command = min(255.0, max(0.0, r.command + min(0.16, max(-0.16, inc))))
        r.d.ctrl[r.arm.grip] = r.command


class Rig(Base):
    def __init__(self) -> None:
        self.number, self.seed = 34, 42
        self.task = scene
        self.extra = {}
        self.last_observation = {}
        self.failed = None
        self.action_log = self.sample_log = self.hit_log = None
        self.before = drive
        self.after = self.allow = None
        self.m = m = mj.MjModel.from_xml_string(ET.tostring(scene.build(), encoding="unicode"))
        self.d = d = mj.MjData(m)
        self.belt = line.Drive(m, d)
        self.arm = Arm(m, d)
        self.mobile = Mobile(m, d)
        self.base = self.mobile.body
        self.sensors = Sensors(m, d)
        self.viewer = None
        self.closed = False
        self.items = {m.body(name).id: name for name in KEYS}
        self.pads = {m.body(f"{s}_pad").id: s for s in ("left", "right")}
        self.wheels = {i for i in range(m.nbody) if m.body(i).name.startswith("wheel_")}
        self.floor = m.geom("floor").id
        self.robot_ids = set(np.flatnonzero(m.body_rootid == self.base).tolist())
        self.bodies = m.geom_bodyid.tolist()
        self.robot_mask = np.r_[m.body_rootid[m.geom_bodyid] == self.base, False]
        self.flex = {int(b): i for i, b in enumerate(m.flex_nodebodyid[::8])}
        self.items.update({b: scene.SOFT[i] for b, i in self.flex.items()})
        self.target = self.filtered = self.setpoint = self.command = 0.0
        self.loaded = False
        self.forces = np.zeros(2)
        self.edges = [m.geom(side + "_pad1").id for side in ("left", "right")]
        self.peaks = np.zeros(m.nflex)
        self.tracked = set[str]()
        self.unregulated = set[str]()
        self.held_peak = np.zeros(m.nflex)
        self.closing_standard = False
        self.log_force: list[list[float]] = []
        self.collisions = self.frames = self.actions = 0
        self.touch = set()
        self.contacts = {}
        self.monitor = None
        self.grasped = set()
        self.lifts = dict.fromkeys(scene.KEYS, 0.0)
        self.initial = {}
        self.last_hit = {}
        self.warming = True
        self.still = 0
        self.complete = False
        self.dest: dict[str, str] = {}
        mj.mj_forward(m, d)
        for _ in range(50):
            self.step()
        self.warming = False
        self.rest = self.widths()
        self.initial = self.snapshot()["objects"]
        self.mobile.verify()
        self.samples = [self.snapshot()]

    @property
    def robot(self) -> Robot:
        return Robot(self)

    def location(self, b: int) -> str:
        if b in self.flex:
            x, y, z = self.vertices[self.flex[b]].mean(axis=(0, 1, 2))
        else:
            x, y, z = self.d.xpos[b] + self.d.xmat[b].reshape(3, 3) @ self.m.body_ipos[b]
        if z < 0.17:
            return "floor"
        if abs(x - line.X) < 0.256 and abs(y + 1.03) < 0.32 and 0.18 < z < 0.495:
            return CONTROL
        for key, (u, v, _) in BINS.items():
            if abs(x - u) < 0.1 and abs(y - v) < 0.159 and 0.47 < z < 0.747:
                return key
        return "line"

    @property
    def vertices(self) -> np.ndarray:
        return self.d.flexvert_xpos.reshape(-1, 5, 4, 3, 3)

    def widths(self) -> np.ndarray:
        v = self.vertices
        return np.linalg.norm((v[:, :, 0] - v[:, :, -1]).mean(axis=(1, 2)), axis=1)

    @property
    def width(self) -> float:
        a, b = self.edges
        return 1000 * (float(np.linalg.norm(self.d.geom_xpos[a] - self.d.geom_xpos[b])) - 0.008)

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
            obj = scene.SOFT[int(max(raw.flex[j]))] if b < 0 else self.items.get(self.bodies[b])
            if x in self.pads and obj:
                side = self.pads[x]
                self.contacts.setdefault(obj, set()).add(side)
                mj.mj_contactForce(self.m, self.d, int(j), wrench)
                self.forces[int(side == "right")] += max(0.0, wrench[0])
            else:
                hits.add((a, b))
                self.last_hit = dict(
                    t=self.elapsed, link=self.m.body(x).name, geom=b, point=raw[int(j)].pos.tolist()
                )
        self.collisions += len(hits - self.touch)
        self.touch = hits
        self.filtered += 0.16 * (float(self.forces.mean()) - self.filtered)
        for k, sides in self.contacts.items():
            if len(sides) == 2:
                self.grasped.add(k)
                if k in scene.SOFT:
                    if self.target:
                        self.tracked.add(k)
                    elif self.closing_standard:
                        self.unregulated.add(k)

    def step(self) -> None:
        super().step()
        if self.warming:
            return
        strain = 1 - self.widths() / self.rest
        self.peaks = np.maximum(self.peaks, strain)
        for i, k in enumerate(scene.SOFT):
            if k in self.contacts:
                self.held_peak[i] = max(self.held_peak[i], strain[i])
        if (
            self.frames % 5 == 0
            and self.still
            and np.max(np.linalg.norm(self.d.cvel[self.m.flex_nodebodyid, 3:], axis=1)) >= 0.025
        ):
            self.still = 0
            self.complete = False
        self.log_force.append([self.target, self.filtered, self.width, *strain])

    def snapshot(self) -> Data:
        s = super().snapshot()
        s["objects"].update(
            dict(zip(scene.SOFT, self.vertices.mean(axis=(1, 2, 3)).tolist(), strict=True))
        )
        return s

    def supports(self, j: int) -> Data:
        """Private evidence of two distinct load-bearing contacts along the long axis."""
        body = self.d.body(scene.KEYS[j])
        axis = body.xmat.reshape(3, 3)[:, 0]
        lower = scene.KEYS[scene.SUPPORTS[j]]
        forces = {"belt": 0.0, "object": 0.0}
        wrench = np.zeros(6)
        for i, c in enumerate(self.d.contact):
            a, b = map(int, c.geom)
            if a < 0 or b < 0:
                continue
            x, y = self.bodies[a], self.bodies[b]
            if body.id not in (x, y):
                continue
            other = self.m.body(y if x == body.id else x).name
            along = float((c.pos - body.xpos) @ axis)
            mj.mj_contactForce(self.m, self.d, i, wrench)
            if other.startswith("slat") and along < -0.04:
                forces["belt"] += float(wrench[0])
            if other == lower and along > 0.04:
                forces["object"] += float(wrench[0])
        return dict(
            support=lower,
            angle_deg=degrees(asin(float(axis[2]))),
            belt_n=forces["belt"],
            object_n=forces["object"],
            both=min(forces.values()) > 0.001,
        )

    def force(self) -> Data:
        return dict(
            target_n=self.target,
            left_n=float(self.forces[0]),
            right_n=float(self.forces[1]),
            mean_n=float(self.forces.mean()),
            filtered_n=self.filtered,
        )

    def state(self) -> Data:
        return {**super().state(), "gripper": self.force(), "width_mm": self.width}

    def stop(self) -> None:
        self.target = 0.0
        self.loaded = False
        super().stop()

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
        if name in ("open_gripper", "close_gripper"):
            if self.complete:
                raise RuntimeError("Cycle terminé")
            if name == "close_gripper" and args:
                self.command = float(self.d.ctrl[self.arm.grip])
                self.target = float(args["force"])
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
                    stable = (
                        stable + 1
                        if min(self.forces) > 0.05
                        and abs(self.filtered - self.target) < 0.07 * self.target
                        else 0
                    )
                    if stable >= 24:
                        self.loaded = True
                        return self.state()
                self.stop()
                raise RuntimeError("Serrage non stabilisé")
            self.target = 0.0
            self.loaded = False
        self.closing_standard = name == "close_gripper"
        try:
            return super().execute(name, args, cancelled)
        finally:
            self.closing_standard = False

    def verdict(self) -> Data:
        res = grade(
            self.dest,
            self.elapsed,
            self.complete and self.actions <= MISSION.max_actions,
            self.collisions,
            tuple(self.grasped),
        )
        res.update(
            regulated=sorted(self.tracked),
            unregulated=sorted(self.unregulated),
            compression_pct=(self.held_peak * 100).tolist(),
            cycle_compression_pct=(100 * self.peaks).tolist(),
            warnings=self.d.warning.number.tolist(),
        )
        res["success"] = bool(
            res["success"]
            and not any(res["warnings"])
            and not self.unregulated
            and self.tracked == set(scene.SOFT)
            and max(self.held_peak) <= 0.2
        )
        return res
