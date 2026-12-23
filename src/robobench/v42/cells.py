"""v4.2 physical checks on the unchanged v4.1 workcells, at solver frequency."""

from __future__ import annotations

from dataclasses import dataclass, field

import mujoco as mj
import numpy as np

from robobench.v4 import lathe, lettuce, pharmacy, trolley
from robobench.v41 import rollers
from robobench.v41.runtime import Rig as Previous


@dataclass
class Load:
    """Experimental threshold below the lightest package's weight, per protected item."""

    duration: dict[int, float] = field(default_factory=dict)
    loaded: bool = False

    def update(self, loads: dict[int, float], dt: float) -> None:
        self.duration = {
            body: self.duration.get(body, 0.0) + dt for body, force in loads.items() if force >= 0.1
        }
        self.loaded |= any(t >= 0.1 - 1e-10 for t in self.duration.values())


def _cargo(r: Rig) -> None:
    if r.number == 25:
        pharmacy.after_step(r)
        key = "crush"
    else:
        trolley.after_step(r)
        key = "damage"
    # Replace the legacy instantaneous test. The original routines use this
    # flag only in verdict(), never to actuate the trolley or advance orders.
    loads: dict[int, float] = {}
    c = r.d.contact
    a, b = r.cargo[c.geom].T
    nz = c.frame[:, 2]
    top = ((a == 2) & (b > 0) & (nz > 0.75)) | ((b == 2) & (a > 0) & (nz < -0.75))
    for j in np.flatnonzero(top):
        body = r.bodies[c.geom[j, int(nz[j] < 0)]]
        mj.mj_contactForce(r.m, r.d, int(j), r.force)
        loads[body] = loads.get(body, 0.0) + float(r.force[0] * abs(nz[j]))
    r.load.update(loads, r.m.opt.timestep)
    r.extra[key] = r.load.loaded


def _plants(r: Rig) -> None:
    lettuce.after_step(r)
    # Include loads transferred by the soil block to a fixed neighbour.
    forces: dict[int, float] = {}
    pairs = r.d.contact.geom
    for j in np.flatnonzero(r.stems[pairs].any(axis=1)):
        mj.mj_contactForce(r.m, r.d, int(j), r.force)
        for g in pairs[j]:
            if r.stems[g]:
                forces[g] = forces.get(g, 0.0) + float(r.force[0])
    r.impulse = {g: r.impulse.get(g, 0.0) + force * r.m.opt.timestep for g, force in forces.items()}
    for g, force in forces.items():
        if force >= 2.0 or r.impulse[g] >= 0.03:
            r.injuries.add(r.m.geom(int(g)).name)
    # Keep the new set separate from the legacy contact-only detector.
    r.extra["damaged"] = r.injuries.copy()
    _pushes(r)


@dataclass
class Push:
    pad: int
    start: np.ndarray
    origin: np.ndarray
    seen: float
    geoms: list[str]
    point: list[float]
    level: int = 0


def _pushes(r: Rig) -> None:
    """One pad driving a free plug sideways, outside a bilateral grasp."""
    for body, name in r.items.items():
        sides = r.contacts.get(name, set())
        event = r.push.get(body)
        if len(sides) == 2 or (event and r.d.time - event.seen > 0.080):
            r.push.pop(body, None)
            event = None
        if not sides and not event or len(sides) == 2:
            continue
        x = r.d.xpos[body, :2]
        if sides:
            pad = r.pad_ids[next(iter(sides))]
            if not event or event.pad != pad:
                # Preserve the physical point through brief solver separations.
                for j, (a, b) in enumerate(r.d.contact.geom):
                    if {r.bodies[a], r.bodies[b]} == {pad, body}:
                        names = [r.m.geom(int(g)).name for g in (a, b)]
                        pos = r.d.contact[j].pos.tolist()
                        event = Push(pad, x.copy(), r.d.xpos[pad, :2].copy(), r.d.time, names, pos)
                        r.push[body] = event
                        break
            assert event
            event.seen = r.d.time
        assert event
        delta = x - event.start
        travel = r.d.xpos[event.pad, :2] - event.origin
        shift = float(np.linalg.norm(delta))
        if shift < 0.005 or delta @ travel < shift * 0.005:
            continue
        monitor = r.sensor_log
        monitor.shift = max(monitor.shift, shift)
        severity = 2 if shift >= 0.030 else 1
        if severity <= event.level:
            continue
        if not event.level:
            r.collisions += 1
        if severity == 2:
            monitor.severe += 1
        event.level = severity
        r.last_hit = dict(
            time=r.elapsed,
            bodies=[r.m.body(event.pad).name, name],
            geoms=event.geoms,
            pos=event.point,
            severity="heavy" if severity == 2 else "impact",
            shift_m=shift,
        )
        if r.hit_log:
            r.hit_log(r.last_hit)


def _clear(r: Rig) -> bool:
    """Conservative world bounds for the swept shield (including handle) and chuck."""
    ids = r.arm_geoms
    aabb = r.m.geom_aabb[ids]
    rot = r.d.geom_xmat[ids].reshape(-1, 3, 3)
    centers = r.d.geom_xpos[ids] + np.einsum("ijk,ik->ij", rot, aabb[:, :3])
    half = np.einsum("ijk,ik->ij", abs(rot), aabb[:, 3:])
    lo, hi = centers - half, centers + half
    return not any(
        np.any(((hi >= low) & (lo <= high)).all(axis=1))
        for low, high in (
            ((0.685, -0.546, 0.755), (0.737, 0.186, 1.230)),
            ((0.737, -0.186, 0.740), (1.040, 0.186, 1.250)),
        )
    )


def _lathe(r: Rig) -> None:
    e = r.extra
    if e["phase"] != "ready":
        lathe.after_step(r)
        return
    # Clear the approach proof on *every* solver step, including between
    # controller samples. A seated blank may be released for clamping.
    for k in tuple(e["approach"]):
        b = r.d.body(k)
        x, y, z = b.xpos
        if (
            len(r.contacts.get(k, ())) != 2
            or x < 0.760
            or abs(y) > 0.012
            or abs(z - lathe.Z) > 0.017
            or abs(b.xmat[0]) < 0.994
        ):
            e["approach"].discard(k)
    for k in tuple(e["inserted"]):
        if k not in e["approach"] and not lathe._in_chuck(r, k):
            e["inserted"].discard(k)
    if e["inserted"] and not r.contacts and not _clear(r):
        # Inhibit start only. Preserve the drop detector while the door is blocked.
        e["steps"] += 1
        if any(r.d.xpos[i, 2] < 0.734 for i in r.items):
            e["fallen"] = True
        return
    lathe.after_step(r)
    e["inserted"].difference_update(e["done"])


def _press(r: Rig) -> None:
    batch = r.extra["pending"]
    if batch is not None:
        name = batch["parts"][0]
        if len(r.contacts.get(name, ())) == 2:
            r.lifted |= float(r.d.body(name).xpos[2]) - r.seated_z >= 0.030
        batch["carried"] = r.lifted
    rollers.after_step(r)
    pending = r.extra["pending"]
    if pending is not None:
        if batch is None:
            r.seated_z = float(r.d.body(pending["parts"][0]).xpos[2])
            r.lifted = False
        # The old 90 cm latch is used only while held, before the next release.
        pending["carried"] = r.lifted


class Rig(Previous):
    def __init__(self, number: int, seed: int = 42, *, version: str = "v4.2"):
        super().__init__(number, seed, version="v4.1" if version == "v4.2" else version)
        if version != "v4.2":
            return
        self.force = np.empty(6)
        if number == 20:
            self.stems = np.array(
                [
                    self.m.geom(i).name.startswith(("stem_", "neighbour"))
                    for i in range(self.m.ngeom)
                ]
            )
            self.impulse: dict[int, float] = {}
            self.injuries: set[str] = set()
            self.push: dict[int, Push] = {}
            self.pad_ids = {name: body for body, name in self.pads.items()}
            self.after = _plants
        elif number == 21:
            self.arm_geoms = np.flatnonzero(self.robot_mask & (self.m.geom_contype != 0))
            self.after = _lathe
        elif number in (25, 26):
            self.load = Load()
            types = np.zeros(self.m.nbody, np.int8)
            for body, name in self.items.items():
                types[body] = 2 if name.startswith("serum") or name in trolley.FRESH else 1
            self.cargo = types[self.m.geom_bodyid]
            self.after = _cargo
        elif number == 28:
            self.seated_z = 0.0
            self.lifted = False
            self.after = _press
