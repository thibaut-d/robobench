"""Physical setup and reference controller for the café."""

import math
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from robobench.api import Data
from robobench.mj.arm import Arm
from robobench.mj.mobile import Mobile
from robobench.mj.model import compose, node
from robobench.mj.scenes import _style
from robobench.mj.sensors import Sensors
from robobench.protocol32 import PROMPT as PROMPT
from robobench.v3.runtime import Rig

from . import VERSION, scene


class Cafe(Rig):
    """Reuse the actual v3 guards and actuation, without changing frozen scene hashes."""

    def __init__(self, seed: int = 42) -> None:
        if seed not in (42, 43):
            raise ValueError("Graines 42 ou 43 uniquement")
        self.number, self.seed = 22, seed
        self.extra = {}
        self.last_observation = {}
        self.failed = None
        self.sample_log = self.hit_log = self.action_log = None
        self.task = scene
        self.before = self.allow = self.after = None
        root = compose("room")
        _style(root, node(root, "asset"), node(root, "worldbody"), "bench")
        scene.furnish(root, seed)
        self.m = m = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
        from .interior import texture

        texture(m)
        self.d = d = mj.MjData(m)
        self.arm = Arm(m, d)
        self.mobile = Mobile(m, d)
        self.base = self.mobile.body
        self.sensors = Sensors(m, d)
        self.viewer = None
        self.closed = False
        self.items = {m.body(key).id: key for key in (*scene.ITEMS, *scene.DISTRACTORS)}
        self.pads = {m.body(s + "_pad").id: s for s in ("left", "right")}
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
        self.lifts = dict.fromkeys(self.items.values(), 0.0)
        self.initial = {}
        self.last_hit = {}
        self.warming = True
        mj.mj_forward(m, d)
        self.wait(0.5)
        self.warming = False
        self.initial = {k: tuple(d.xpos[b].tolist()) for b, k in self.items.items()}
        self.mobile.verify()
        self.samples = [self.snapshot()]
        self.carry = dict.fromkeys(self.items.values(), 0.0)
        self.prev = d.xpos[self.base, :2].copy()
        self.record: list[np.ndarray] = [d.qpos.copy()]
        self.stages: list[Data] = []

    def step(self) -> None:
        super().step()
        if self.warming:
            return
        base = self.d.xpos[self.base, :2]
        for k, sides in self.contacts.items():
            if len(sides) == 2:
                self.carry[k] += math.dist(base, self.prev)
        self.prev[:] = base
        self.record.append(self.d.qpos.copy())

    def trace(self) -> Data:
        return dict(
            protocol=VERSION,
            prompt=PROMPT,
            seed=self.seed,
            stages=self.stages,
            sim_seconds=self.elapsed,
            actions=self.actions,
            collisions=self.collisions,
            lifts=self.lifts,
            carry=self.carry,
            initial=self.initial,
            final=self.snapshot(),
            frequency=100,
        )

    def verdict(self) -> Data:
        """Judge a completed run on a second rig, leaving this simulation untouched."""
        from contextlib import closing

        from .judge import measure

        with closing(Cafe(self.seed)) as offline:
            return measure(offline, np.asarray(self.record), self.trace())

    def stage(self, key: str, action: str) -> None:
        self.stages.append(dict(frame=self.frames, item=key, action=action))

    def service(self, order: list[str]) -> None:
        from robobench.v3.operations import DRIVE, _drive

        self.stage(order[0], "start")
        self.robot.move_forward(DRIVE)
        for i, k in enumerate(order):
            piece = scene.ITEMS[k]
            x, y, z = self.d.body(k).xpos.tolist()
            self.stage(k, "approach")
            self.move(x, y, 1.0)
            self.stage(k, "pick")
            self.move(x, y, z + piece.grip)
            self.robot.close_gripper()
            self.move(x, y, 1.0)
            self.check_hold(k)
            self.stage(k, "carry")
            _drive(self, False)
            self.check_hold(k)
            x, y, h = piece.target
            self.stage(k, "place")
            if k == "pot":
                self.robot.move_arm(0.32, 0.174, 0.983, [0, 0, 1, 0], "robot")
            self.move(x, y, 1.0)
            self.check_hold(k)
            offset = float(self.d.site_xpos[self.arm.site, 2] - self.d.body(k).xpos[2])
            self.move(x, y, h + offset + 0.004)
            self.check_hold(k)
            self.stage(k, "release")
            self.robot.open_gripper()
            self.move(x, y, 1.0)
            self.stage(k, "return")
            if i + 1 < len(order):
                _drive(self, True)
            else:
                self.robot.move_arm_to_pose("stow")
        self.wait(2.2)

    def check_hold(self, key: str) -> None:
        if self.snapshot()["bilateral"] != [key]:
            raise RuntimeError(f"Prise perdue {key} {self.contacts} {self.d.body(key).xpos}")
