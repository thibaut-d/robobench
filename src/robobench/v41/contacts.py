"""Private contact measurements. Forces in N, impulse in N s, shifts in m."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import mujoco as mj
import numpy as np

from robobench.api import Data

if TYPE_CHECKING:
    from .runtime import Rig


@dataclass
class Touch:
    origin: np.ndarray | None
    peak: float = 0.0
    impulse: float = 0.0
    shift: float = 0.0
    severity: int = 0

    def add(self, force: float, dt: float, shift: float) -> int:
        self.peak = max(self.peak, force)
        self.impulse += force * dt
        self.shift = max(self.shift, shift)
        if self.peak >= 120 or self.impulse >= 1.0 or self.shift >= 0.030:
            return 2
        if self.peak >= 30 or self.impulse >= 0.15 or self.shift >= 0.005:
            return 1
        return 0


class Monitor:
    def __init__(self) -> None:
        self.active: dict[tuple[int, int], Touch] = {}
        self.minor = self.severe = 0
        self.peak = self.impulse = self.shift = 0.0
        self.force = np.zeros(6)

    def metrics(self) -> Data:
        return dict(
            minor_contacts=self.minor,
            heavy_contacts=self.severe,
            peak_normal_n=self.peak,
            max_impulse_ns=self.impulse,
            max_shift_m=self.shift,
        )

    def step(self, r: Rig) -> None:
        raw = r.d.contact
        pairs = raw.geom
        r.contacts = {}
        forces: dict[tuple[int, int], float] = {}
        locations: dict[tuple[int, int], tuple[int, int, int]] = {}
        for j in np.flatnonzero(r.robot_mask[pairs].any(axis=1)):
            a, b = map(int, pairs[j])
            x, y = r.bodies[a], r.bodies[b]
            if x not in r.robot_ids:
                a, b, x, y = b, a, y, x
            if (x in r.wheels and b == r.floor) or (x in r.pads and y in r.pads):
                continue
            if x in r.pads and y in r.items:
                r.contacts.setdefault(r.items[y], set()).add(r.pads[x])
                continue
            if r.allow and r.allow(r, a, b):
                continue
            key = (x, y)
            mj.mj_contactForce(r.m, r.d, int(j), self.force)
            forces[key] = forces.get(key, 0.0) + abs(float(self.force[0]))
            locations[key] = (a, b, int(j))
        for name, sides in r.contacts.items():
            if len(sides) == 2 and name in r.initial:
                r.grasped.add(name)
                r.lifts[name] = max(
                    r.lifts[name], float(r.d.body(name).xpos[2]) - r.initial[name][2]
                )
        for pair in self.active.keys() - forces.keys():
            del self.active[pair]
        for pair, force in forces.items():
            x, y = pair
            new = pair not in self.active
            if new:
                origin = (
                    r.d.xpos[y].copy() if y in r.items and r.items[y] not in r.contacts else None
                )
                self.active[pair] = Touch(origin)
                self.minor += 1
            event = self.active[pair]
            if y in r.items and r.items[y] in r.contacts:
                event.origin = None
            shift = (
                float(np.linalg.norm(r.d.xpos[y] - event.origin))
                if event.origin is not None
                else 0.0
            )
            level = event.add(force, r.m.opt.timestep, shift)
            self.peak = max(self.peak, event.peak)
            self.impulse = max(self.impulse, event.impulse)
            self.shift = max(self.shift, event.shift)
            if new or level > event.severity:
                if level and not event.severity:
                    self.minor -= 1
                    r.collisions += 1
                if level == 2:
                    self.severe += 1
                event.severity = level
                a, b, idx = locations[pair]
                hit = dict(
                    time=r.elapsed,
                    bodies=[r.m.body(i).name for i in pair],
                    geoms=[r.m.geom(i).name or i for i in (a, b)],
                    pos=raw[idx].pos.tolist(),
                    severity=("minor", "impact", "heavy")[level],
                    peak_n=event.peak,
                    impulse_ns=event.impulse,
                    shift_m=event.shift,
                )
                if level:
                    r.last_hit = hit
                if r.hit_log:
                    r.hit_log(hit)
