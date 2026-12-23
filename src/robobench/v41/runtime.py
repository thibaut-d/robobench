"""Common physics and privileged measurements for the five v4 scenarios."""

import importlib
from collections.abc import Callable
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from robobench.api import Data
from robobench.mj.arm import Arm
from robobench.mj.mobile import Mobile
from robobench.mj.model import compose, node
from robobench.mj.scenes import _style
from robobench.mj.sensors import Sensors
from robobench.v3.factory import hall
from robobench.v4.runtime import Rig as BaseRig

from .contacts import Monitor


class Rig(BaseRig):
    """Same UR10e, gripper, wheels and command guards as the baseline simulator."""

    mobile: Mobile

    def __init__(self, number: int, seed: int = 42, *, version: str = "v4.1"):
        self.legacy = version == "v4"
        self.sensor_log = Monitor()
        self.number, self.seed = number, seed
        self.extra: Data = {}
        self.last_observation: Data = {}
        self.failed: str | None = None
        self.action_log: Callable[[Data], None] | None = None
        self.sample_log: Callable[[Data], None] | None = None
        self.hit_log: Callable[[Data], None] | None = None
        if number != 28 or self.legacy:
            super().__init__(number, seed)
            return
        self.task = importlib.import_module("robobench.v41.rollers")
        self.before = getattr(self.task, "before_step", None)
        self.after = getattr(self.task, "after_step", None)
        self.allow = getattr(self.task, "allow_contact", None)
        root = compose("room")
        _style(root, node(root, "asset"), node(root, "worldbody"), "bench")
        hall(root, 0)
        names = self.task.furnish(root, number, seed)
        if not names or len(set(names)) != len(names):
            raise ValueError("Inventaire vide ou incohérent")
        self.m = m = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
        self.d = d = mj.MjData(m)
        self.arm = Arm(m, d)
        self.mobile = Mobile(m, d)
        self.base = self.mobile.body
        self.sensors = Sensors(m, d)
        self.viewer = None
        self.closed = False
        self.items = {m.body(name).id: name for name in names}
        self.pads = {m.body(f"{s}_pad").id: s for s in ("left", "right")}
        self.wheels = {i for i in range(m.nbody) if m.body(i).name.startswith("wheel_")}
        self.floor = m.geom("floor").id
        self.robot_ids = set(np.flatnonzero(m.body_rootid == self.base).tolist())
        self.bodies = m.geom_bodyid.tolist()
        self.robot_mask = m.body_rootid[m.geom_bodyid] == self.base
        self.collisions = 0
        self.touch = set()
        self.contacts = {}
        self.monitor = None
        self.actions = 0
        self.grasped: set[str] = set()
        self.lifts = dict.fromkeys(names, 0.0)
        self.initial: dict[str, tuple[float, float, float]] = {}
        self.last_hit: Data = {}
        self.frames = 0
        self.warming = True
        mj.mj_forward(m, d)
        for _ in range(50):
            self.step()
        self.warming = False
        self.initial = {
            name: (float(d.xpos[b, 0]), float(d.xpos[b, 1]), float(d.xpos[b, 2]))
            for b, name in self.items.items()
        }
        self.mobile.verify()
        self.samples = [self.snapshot()]

    def _contacts(self) -> None:
        if self.warming or self.legacy:
            super()._contacts()
        else:
            self.sensor_log.step(self)

    def verdict(self) -> Data:
        return super().verdict() | ({} if self.legacy else self.sensor_log.metrics())
