"""Private MuJoCo implementation. All actions go through the standard Robot API."""

import math
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from robobench.api import Data
from robobench.mj.arm import Arm
from robobench.mj.mobile import Mobile
from robobench.mj.sensors import Sensors
from robobench.v3.field import soil_materials
from robobench.v3.runtime import Rig as Base

from . import WEEDING, field
from .field import SURFACE, WEEDS, build


def allow(r: "Rig", a: int, b: int) -> bool:
    return r.bodies[b] in r.crop_ids or (
        r.m.geom(a).name.startswith(("rail", "tray")) and r.bodies[b] in r.items
    )


def resistance(r: "Rig") -> None:
    for body, name in r.items.items():
        v = r.d.qvel[r.vertical[body]]
        depth = SURFACE - r.d.xpos[body, 2]
        load = (
            0.0
            if name in r.released or depth <= 0
            else min(1.8, max(0.0, v * 36)) * min(1.0, depth / 0.01)
        )
        r.d.xfrc_applied[body, 2] = -load
        if len(r.contacts.get(name, ())) == 2:
            r.peak[name] = max(r.peak[name], float(load))


def judge(r: "Rig") -> None:
    if r.warming:
        return
    d = r.d
    ids = r.crop_array
    off = np.max(np.abs(d.xpos[ids] - r.origins), axis=1)
    for i in np.flatnonzero((off > 0.012) | (d.xmat[ids, 8] < 0.94)):
        r.damage.add(int(ids[i]))
    # Lateral extent in world coordinates of both drive tyres and the ball supports.
    # The cylinder axis is local Y. The tread is narrower than its shoulders.
    side = abs(d.xmat[r.base, 1])
    radial = math.sqrt(max(0.0, 1.0 - side * side))
    radius = max(0.114 * radial + 0.030 * side, 0.120 * radial + 0.009 * side)
    edge = max(abs(d.xpos[b, 0]) + (radius if b in r.drives else 0.06) for b in r.wheels)
    r.clearance = min(r.clearance, 0.46 - edge)
    if edge > 0.46:
        r.incursion = True
    pairs = d.contact.geom
    involved = r.m.geom_bodyid[pairs]
    for j in np.flatnonzero(r.crop_mask[involved].any(axis=1) & (involved != 0).all(axis=1)):
        force = np.zeros(6)
        mj.mj_contactForce(r.m, d, int(j), force)
        for b in involved[j]:
            if b in r.crop_ids:
                r.rub.add(int(b))
                r.impulse[b] += max(0.0, force[0] - 1.0) * r.m.opt.timestep
                if force[0] > 12 or r.impulse[b] > 0.08:
                    r.damage.add(int(b))
    base = d.xpos[r.base]
    rot = d.xmat[r.base].reshape(3, 3)
    for b, k in r.items.items():
        # Lowest corner of the root plug, including inverted or tilted poses.
        bottom = (
            d.xpos[b, 2]
            - 0.016 * (abs(d.xmat[b, 6]) + abs(d.xmat[b, 7]))
            + min(0.0, 0.042 * d.xmat[b, 8])
        )
        if k not in r.released and bottom > SURFACE:
            r.released.add(k)
            if len(r.contacts.get(k, ())) == 2 and r.peak[k] > 0.2 and d.xmat[b, 8] > 0.8:
                r.extracted.add(k)
                r.at[k] = base[:2].tolist()
        if k not in r.extracted:
            continue
        pos = rot.T @ (d.xpos[b] - base)
        end = pos + 0.14 * (rot.T @ d.xmat[b].reshape(3, 3)[:, 2])
        inside = all(
            abs(p[0] - 0.601) < 0.146 and abs(p[1] + 0.441) < 0.174 and 0.48 < p[2] < 0.76
            for p in (pos, end)
        )
        if inside and k not in r.contacts and np.linalg.norm(d.cvel[b, 3:]) < 0.055:
            r.stable[k] += r.m.opt.timestep
        else:
            r.stable[k] = 0.0


class Rig(Base):
    def __init__(self, seed: int = 42):
        self.number, self.seed = 30, seed
        self.task = field
        self.extra = {}
        self.last_observation = {}
        self.failed = None
        self.action_log = self.sample_log = self.hit_log = None
        self.before = resistance
        self.after = judge
        self.allow = allow
        self.m = m = mj.MjModel.from_xml_string(ET.tostring(build(seed), encoding="unicode"))
        soil_materials(m)
        self.d = d = mj.MjData(m)
        self.arm = Arm(m, d)
        self.mobile = Mobile(m, d)
        self.base = self.mobile.body
        self.sensors = Sensors(m, d)
        self.viewer = None
        self.closed = False
        self.items = {m.body(name).id: name for name in WEEDS}
        self.pads = {m.body(f"{s}_pad").id: s for s in ("left", "right")}
        self.wheels = {i for i in range(m.nbody) if m.body(i).name.startswith("wheel_")}
        self.drives = {m.body(f"wheel_{s}").id for s in ("left", "right")}
        self.clearance = 0.46
        self.floor = m.geom("floor").id
        self.robot_ids = set(np.flatnonzero(m.body_rootid == self.base).tolist())
        self.bodies = m.geom_bodyid.tolist()
        self.robot_mask = m.body_rootid[m.geom_bodyid] == self.base
        self.crop_mask = np.array([m.body(i).name.startswith("crop") for i in range(m.nbody)])
        self.crop_array = np.flatnonzero(self.crop_mask)
        self.crop_ids = set(self.crop_array.tolist())
        self.damage: set[int] = set()
        self.rub: set[int] = set()
        self.impulse = np.zeros(m.nbody)
        self.incursion = False
        self.extracted: set[str] = set()
        self.released: set[str] = set()
        self.at: Data = {}
        self.peak = dict.fromkeys(WEEDS, 0.0)
        self.stable = dict.fromkeys(WEEDS, 0.0)
        self.vertical = {b: m.body(b).dofadr[0] + 2 for b in self.items}
        self.collisions = self.frames = self.actions = 0
        self.touch = set()
        self.contacts = {}
        self.monitor = None
        self.grasped = set()
        self.lifts = dict.fromkeys(WEEDS, 0.0)
        self.initial = {}
        self.last_hit = {}
        self.warming = True
        mj.mj_forward(m, d)
        for _ in range(50):
            self.step()
        self.warming = False
        self.initial = self.snapshot()["objects"]
        self.origins = d.xpos[self.crop_array].copy()
        self.mobile.verify()
        self.samples = [self.snapshot()]
        self.distance = 0.0
        self.prev = d.xpos[self.base, :2].copy()

    def step(self) -> None:
        super().step()
        if not self.warming:
            p = self.d.xpos[self.base, :2]
            self.distance += math.dist(self.prev, p)
            self.prev[:] = p

    def verdict(self) -> Data:
        got = [k for k, t in self.stable.items() if t >= 0.5]
        return dict(
            success=len(got) == len(WEEDS)
            and not self.damage
            and not self.incursion
            and not self.contacts
            and not self.collisions
            and self.actions <= WEEDING.max_actions,
            extracted=sorted(self.extracted),
            collected=got,
            extracted_fraction=len(self.extracted) / len(WEEDS),
            collected_fraction=len(got) / len(WEEDS),
            damaged=len(self.damage),
            brushed=len(self.rub - self.damage),
            wheel_incursion=self.incursion,
            min_wheel_clearance_m=self.clearance,
            travel_m=self.distance,
            peak_resistance_n=self.peak,
            collisions=self.collisions,
        )
