"""Feedback uses only force and finger position. Flex vertices are private."""

from collections.abc import Callable

import mujoco as mj
import numpy as np

from robobench.api import Data
from robobench.mj.arm import Arm
from robobench.mj.mobile import Mobile
from robobench.mj.sensors import Sensors
from robobench.softbench.runtime import Rig as Fixture

from .scene import build


class Rig(Fixture):
    def __init__(self, n: int, seed: int) -> None:
        self.m = m = mj.MjModel.from_xml_string(build(n, seed))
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
        self.n = n
        self.rigid = {m.body(f"case{i}").id: m.nflex + i for i in range(2 if n == 33 else 0)}
        self.delicate = {i for i in range(m.ngeom) if m.geom(i).name.startswith("delicate_")}
        self.warming = True
        self.record: Callable[[], None] | None = None
        for _ in range(50):
            self.step()
        self.warming = False
        self.mobile.verify()
        self.samples = []

    @property
    def vertices(self) -> np.ndarray:
        return self.d.flexvert_xpos.reshape(self.m.nflex, -1, 3)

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
            if (
                x in self.pads
                and b not in self.delicate
                and (b < 0 or self.bodies[b] in self.rigid)
            ):
                obj = int(max(raw.flex[j])) if b < 0 else self.rigid[self.bodies[b]]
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

    def centres(self) -> list[list[float]]:
        return self.vertices.mean(axis=1).tolist() + [self.d.xpos[i].tolist() for i in self.rigid]

    def snapshot(self) -> Data:
        s = super().snapshot()
        s["objects"] = {str(i): p for i, p in enumerate(self.centres())}
        return s
