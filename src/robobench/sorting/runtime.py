"""Local pilot. The command clock deliberately excludes client thinking time."""

from collections.abc import Callable
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from robobench.api import Data
from robobench.mj.arm import Arm
from robobench.mj.mobile import Mobile
from robobench.mj.sensors import Sensors
from robobench.v3.runtime import Rig as Base

from . import MISSION, line, scene
from .score import grade
from .tools import SortingRobot, check


def drive(r: "Rig") -> None:
    r.belt.advance()


class Rig(Base):
    def __init__(self) -> None:
        self.number, self.seed = 31, 42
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
        self.items = {m.body(name).id: name for name in scene.KEYS}
        self.pads = {m.body(f"{s}_pad").id: s for s in ("left", "right")}
        self.wheels = {i for i in range(m.nbody) if m.body(i).name.startswith("wheel_")}
        self.floor = m.geom("floor").id
        self.robot_ids = set(np.flatnonzero(m.body_rootid == self.base).tolist())
        self.bodies = m.geom_bodyid.tolist()
        self.robot_mask = m.body_rootid[m.geom_bodyid] == self.base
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
        self.initial = self.snapshot()["objects"]
        self.mobile.verify()
        self.samples = [self.snapshot()]

    @property
    def robot(self) -> SortingRobot:
        return SortingRobot(self)

    def location(self, b: int) -> str:
        x, y, z = self.d.xpos[b] + self.d.xmat[b].reshape(3, 3) @ self.m.body_ipos[b]
        if z < 0.17:
            return "floor"
        if abs(x - line.X) < 0.256 and abs(y + 1.03) < 0.32 and 0.18 < z < 0.495:
            return scene.CONTROL
        for key, (u, v, _) in scene.BINS.items():
            if abs(x - u) < 0.1 and abs(y - v) < 0.159 and 0.47 < z < 0.747:
                return key
        return "line"

    def step(self) -> None:
        super().step()
        if self.warming:
            return
        if self.frames % 5 == 0:
            now = {k: self.location(b) for b, k in self.items.items()}
            settled = (
                not self.contacts
                and "line" not in now.values()
                and all(
                    np.linalg.norm(self.d.cvel[b, 3:]) < 0.025
                    and np.linalg.norm(self.d.cvel[b, :3]) < 0.6
                    for b in self.items
                )
            )
            self.still = self.still + 1 if settled and now == self.dest else 0
            self.dest = now
            if self.still >= 12:
                self.belt.target = 0.0
                self.complete = self.belt.speed == 0

    def stop(self) -> None:
        self.belt.target = 0.0
        super().stop()
        while self.belt.speed > 0:
            self.step()

    def state(self) -> Data:
        return {
            **super().state(),
            "mobile": False,
            "belt": self.belt.status(),
            "complete": self.complete,
        }

    def execute(self, name: str, args: Data, cancelled: Callable[[], bool]) -> Data:
        check(name, args, "C")
        if self.complete and name not in ("stop", "get_robot_state", "observe"):
            raise RuntimeError("Cycle terminé")
        if name == "set_belt_speed":
            if cancelled():
                raise InterruptedError
            self.belt.target = float(args["speed"])
            return self.state()
        if name == "wait_belt":
            before = self.collisions
            for _ in range(round(100 * args["seconds"])):
                if self.complete:
                    break
                if cancelled():
                    self.stop()
                    raise InterruptedError
                self.step()
                if self.collisions > before:
                    self.stop()
                    raise RuntimeError("Contact inattendu, mouvement interrompu")
            return self.state()
        return super().execute(name, args, cancelled)

    def verdict(self) -> Data:
        return grade(
            self.dest,
            self.elapsed,
            self.complete and self.actions <= MISSION.max_actions,
            self.collisions,
            tuple(self.grasped),
        )
