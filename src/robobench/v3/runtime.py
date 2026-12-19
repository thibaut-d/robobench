"""Common physics and privileged measurements for new v3 scenarios."""

import importlib
from collections.abc import Callable
from typing import Any
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from robobench.api import Data
from robobench.mj.arm import Arm
from robobench.mj.mobile import Mobile
from robobench.mj.model import compose, node
from robobench.mj.safety import Monitor
from robobench.mj.scenes import _style, populate
from robobench.mj.sensors import Sensors

from .bedroom import Bedroom
from .catalog import MODULES


class Rig(Bedroom):
    """Same UR10e, gripper, wheels and command guards as the baseline simulator."""

    mobile: Mobile

    def __init__(self, number: int, seed: int = 42):
        self.number, self.seed = number, seed
        self.extra: Data = {}
        self.last_observation: Data = {}
        self.failed: str | None = None
        self.action_log: Callable[[Data], None] | None = None
        self.sample_log: Callable[[Data], None] | None = None
        self.hit_log: Callable[[Data], None] | None = None
        self.task = importlib.import_module("." + MODULES[number], __package__)
        self.before = getattr(self.task, "before_step", None)
        self.after = getattr(self.task, "after_step", None)
        self.allow = getattr(self.task, "allow_contact", None)
        root = compose("room")
        if number == 24:
            populate(root, "challenge20", seed)
        else:
            _style(root, node(root, "asset"), node(root, "worldbody"), "bench")
        names = self.task.furnish(root, number, seed)
        if number in (20, 27):
            from .field import field, soil_materials

            field(root, number)
        if number in (21, 25, 26, 28):
            from .factory import hall

            hall(root, number)
        if not names or len(set(names)) != len(names):
            raise ValueError("Inventaire vide ou incohérent")
        self.m = m = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
        if number in (20, 27):
            soil_materials(m)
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
        if number == 24:
            self.monitor = Monitor(m, d, self.items, 20, seed)
            # A carrier is not a robot link. Map its contacts to passive support
            # in the historic damage monitor. Human protection uses raw contacts.
            self.monitor.bodies = [
                b if b in self.robot_ids or b in self.items else 0 for b in self.bodies
            ]
        self.mobile.verify()
        self.samples = [self.snapshot()]

    @property
    def elapsed(self) -> float:
        return max(0.0, self.d.time - 0.5)

    def fail(self, reason: str) -> None:
        self.failed = reason
        raise RuntimeError(reason)

    def _contacts(self) -> None:
        hits = set()
        self.contacts = {}
        raw = self.d.contact
        pairs = raw.geom
        # Reject furniture and resting object contacts before crossing the Python boundary.
        for j in np.flatnonzero(self.robot_mask[pairs].any(axis=1)):
            a, b = int(pairs[j, 0]), int(pairs[j, 1])
            x, y = self.bodies[a], self.bodies[b]
            if x not in self.robot_ids:
                if y not in self.robot_ids:
                    continue
                a, b, x, y = b, a, y, x
            if x in self.wheels and b == self.floor:
                continue
            if x in self.pads and y in self.items:
                self.contacts.setdefault(self.items[y], set()).add(self.pads[x])
                continue
            if self.allow and self.allow(self, a, b):
                continue
            pair = (min(x, y), max(x, y))
            if pair not in self.touch and pair not in hits:
                self.last_hit = {
                    "time": self.elapsed,
                    "bodies": [self.m.body(i).name for i in (x, y)],
                    "geoms": [self.m.geom(i).name or i for i in (a, b)],
                    "pos": raw[int(j)].pos.tolist(),
                }
                if self.hit_log:
                    self.hit_log(self.last_hit)
            hits.add(pair)
        self.collisions += len(hits - self.touch)
        self.touch = hits
        if self.monitor is not None:
            self.monitor.step(self.m, self.d, self.contacts)
        for name, sides in self.contacts.items():
            if len(sides) == 2 and name in self.initial:
                self.grasped.add(name)
                self.lifts[name] = max(
                    self.lifts[name], float(self.d.body(name).xpos[2]) - self.initial[name][2]
                )

    def step(self) -> None:
        for _ in range(5):
            self.arm.gravity()
            if self.before:
                self.before(self)
            mj.mj_step(self.m, self.d)
            self.mobile.tick()
            self._contacts()
            if self.after:
                self.after(self)
        mj.mj_forward(self.m, self.d)
        if not self.warming:
            self.frames += 1
            if self.frames % 10 == 0:
                snap = self.snapshot()
                self.samples.append(snap)
                if self.sample_log:
                    self.sample_log(snap)
        if self.viewer is not None:
            self.viewer.sync()

    def wait(self, seconds: float) -> None:
        for _ in range(round(100 * seconds)):
            self.step()

    def execute(self, name: str, args: Data, cancelled: Callable[[], bool]) -> Data:
        if self.failed is not None and name != "stop":
            raise RuntimeError(self.failed)
        result = super().execute(name, args, cancelled)
        if name == "observe" and hasattr(self.task, "observed"):
            self.last_observation = result
            self.task.observed(self, args["camera"])
        return result

    def call(self, name: str, args: Data) -> Data:
        entry: Data = {
            "index": self.actions + 1,
            "name": name,
            "arguments": args,
            "start": self.elapsed,
        }
        try:
            result = super().call(name, args)
            if name == "observe":
                entry["image"] = result["image"]
            return result
        except Exception as exc:
            entry["error"] = str(exc)
            raise
        finally:
            if self.action_log:
                entry.update(
                    end=self.elapsed,
                    contacts=list(self.contacts),
                    collisions=self.collisions,
                )
                self.action_log(entry)

    def verdict(self) -> dict[str, Any]:
        result = dict(self.task.verdict(self))
        result["success"] = bool(
            result["success"] and not self.failed and not self.collisions and not self.contacts
        )
        return result
