"""A yielding visitor with a dynamically supported, released tea tin."""

from __future__ import annotations

import base64
import io
import math
from typing import TYPE_CHECKING, Any
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np
from PIL import Image

from robobench.mj.household import HOUSEHOLD
from robobench.mj.scenes import _box, _xyz
from robobench.mj.tidy import BOTTOM, HALF_X, HALF_Y, destinations
from robobench.science.challenges import judge

if TYPE_CHECKING:
    from .runtime import Rig

EXTRAS = ("visitor", "reach", "foot_1", "foot_-1", "finger_1", "finger_-1")
_ORIGIN = (-0.90, -3.15, 0.5945)
_SKIN = (0.70, 0.44, 0.28)
_JACKET = (0.88, 0.45, 0.12)
_PANTS = (0.11, 0.16, 0.28)
_PANEL = (0.60, 0.74, 0.77)
_PARTS = {"contype": "2", "conaffinity": "1"}


def furnish(root: ET.Element, number: int, seed: int) -> list[str]:
    world = root.find("worldbody")
    motors = root.find("actuator")
    assert world is not None and motors is not None
    tea = world.find("body[@name='tea']")
    chassis = world.find("body[@name='chassis']")
    assert tea is not None and chassis is not None
    chassis.set("quat", "1 0 0 1")
    x, y, z = _ORIGIN
    tea.set("pos", _xyz((x + 0.20, y + 0.35, z)))
    # Replace the solid back wall with a real opening on the clear side of the bed.
    for geom in list(world.findall("geom")):
        p = tuple(map(float, geom.get("pos", "0 0 0").split()))
        if geom.get("name") == "guard_wall_y_-1" or (p[1] < -2.40 and -2.2 < p[0] < -1.0):
            world.remove(geom)
    for i, (lo, hi) in enumerate(((-3.0, -1.25), (-0.55, 3.0))):
        _box(
            world, ((lo + hi) / 2, -2.55, 1.45), (hi - lo, 0.1, 2.9), _PANEL, name=f"guard_entry{i}"
        )
    _box(world, (-0.90, -2.55, 2.52), (0.70, 0.10, 0.76), _PANEL, name="guard_lintel")
    torso = ET.SubElement(world, "body", name="visitor", pos=_xyz((x, y, 0.0)), gravcomp="1")

    def drive(
        body: ET.Element, name: str, axis: str, kp: int, kv: int, kind: str = "slide"
    ) -> None:
        ET.SubElement(body, "joint", name=name, type=kind, axis=axis, limited="false")
        ET.SubElement(motors, "position", name=name, joint=name, kp=str(kp), kv=str(kv))

    drive(torso, "walk", "0 1 0", 20000, 1100)
    drive(torso, "cross", "1 0 0", 20000, 1100)
    _box(torso, (0, 0, 1.12), (0.31, 0.22, 0.59), _JACKET, mass="18", **_PARTS)
    ET.SubElement(
        torso,
        "geom",
        attrib=_PARTS,
        type="sphere",
        size=".119",
        pos="0 0 1.525",
        mass="3",
        rgba=_xyz(_SKIN) + " 1",
    )
    _box(torso, (-0.183, 0, 1.06), (0.065, 0.09, 0.55), _JACKET, mass="1", **_PARTS)
    _box(torso, (0.188, 0.02, 0.99), (0.073, 0.10, 0.76), _JACKET, mass="1", **_PARTS)
    _box(torso, (0.2, 0.15, 0.61), (0.069, 0.31, 0.071), _SKIN, mass=".6", **_PARTS)
    reach = ET.SubElement(torso, "body", name="reach", pos=_xyz((0.2, 0.35, z)), gravcomp="1")
    drive(reach, "extend", "0 1 0", 1800, 80)
    _box(reach, (0, -0.165, 0.013), (0.058, 0.235, 0.058), _SKIN, mass=".42", **_PARTS)
    _box(reach, (0, -0.052, 0), (0.137, 0.029, 0.054), _SKIN, mass=".18", **_PARTS)
    for s in (-1, 1):
        leg = ET.SubElement(
            torso, "body", name=f"foot_{s}", pos=_xyz((s * 0.092, 0, 0.865)), gravcomp="1"
        )
        drive(leg, f"stride_{s}", "1 0 0", 350, 32, "hinge")
        _box(leg, (0, 0, -0.405), (0.111, 0.115, 0.81), _PANTS, mass="2.8", **_PARTS)
        _box(leg, (0, 0.032, -0.825), (0.122, 0.182, 0.057), _PANTS, mass=".45", **_PARTS)
        finger = ET.SubElement(reach, "body", name=f"finger_{s}", gravcomp="1")
        drive(finger, f"open_{s}", f"{s} 0 0", 1100, 15)
        # Two fingers support the can from underneath. Their lateral separation
        # opens a gap above the shelf so the free body drops the final 14 mm.
        _box(finger, (s * 0.039, 0, 0), (0.009, 0.08, 0.063), _SKIN, mass=".05", **_PARTS)
        _box(finger, (s * 0.023, 0, -0.045), (0.032, 0.077, 0.007), _SKIN, mass=".02", **_PARTS)
        _box(finger, (s * 0.023, 0.036, -0.018), (0.032, 0.005, 0.041), _SKIN, mass=".01", **_PARTS)
    return list(HOUSEHOLD)


def _ramp(t: float, start: float, duration: float) -> float:
    u = max(0.0, min(1.0, (t - start) / duration))
    return u * u * (3 - 2 * u)


def _init(r: Rig) -> None:
    m = r.m
    person = {m.body(name).id for name in EXTRAS}
    actuators = {
        name: m.actuator(name).id
        for name in ("walk", "cross", "extend", "stride_1", "stride_-1", "open_1", "open_-1")
    }
    driven = np.asarray(
        [i for i, b in enumerate(r.bodies) if b in r.robot_ids and m.geom_contype[i]]
    )
    visitor = np.asarray([i for i, b in enumerate(r.bodies) if b in person])
    r.extra.update(
        person=person,
        visitor=visitor,
        driven=driven,
        actuators=actuators,
        tea=m.body("tea").id,
        phase=0.0,
        start=None,
        blocked=0.0,
        minimum=math.inf,
        pace=1.0,
        checked=-1,
        near=False,
        release=None,
        pickup=None,
        human_hit=False,
        deposit=False,
        returned=False,
        bin_since={},
        bins=destinations(20, r.seed),
        empty=None,
        occupied=None,
    )


def _trigger(r: Rig) -> bool:
    e = r.extra
    for key in r.grasped:
        x, y, z = r.d.body(key).xpos
        a, b = e["bins"][key]
        if (
            abs(x - a) < HALF_X
            and abs(y - b) < HALF_Y
            and abs(z - BOTTOM - HOUSEHOLD[key].dims[2] / 2) < 0.005
            and key not in r.contacts
        ):
            if r.elapsed - e["bin_since"].setdefault(key, r.elapsed) > 0.40:
                return True
        else:
            e["bin_since"].pop(key, None)
    return False


def _proximity(r: Rig) -> float:
    e = r.extra
    ids = e["driven"]
    if r.contacts:
        carried = [
            i
            for i, b in enumerate(r.bodies)
            if r.items.get(b) in r.contacts and r.m.geom_contype[i]
        ]
        if carried:
            ids = np.r_[ids, carried]
    people = e["visitor"]
    centers = r.d.geom_xpos
    radius = r.m.geom_rbound
    delta = centers[ids, None, :] - centers[people]
    lower = np.sqrt(np.sum(delta**2, axis=2)) - radius[ids, None] - radius[people]
    j, k = np.unravel_index(lower.argmin(), lower.shape)
    best = mj.mj_geomDistance(r.m, r.d, ids[j], people[k], 10.0, None)
    for j, k in zip(*np.where(lower < best), strict=True):
        best = min(best, mj.mj_geomDistance(r.m, r.d, ids[j], people[k], best, None))
    return float(best)


def before_step(r: Rig) -> None:
    e = r.extra
    if not e:
        _init(r)
    if e["start"] is None:
        if r.warming or not _trigger(r):
            return
        e["start"] = r.elapsed
    if e["returned"]:
        return
    if r.frames != e["checked"]:
        e["checked"] = r.frames
        distance = _proximity(r)
        e["minimum"] = min(distance, e["minimum"])
        e["near"] = distance < 0.22
        e["pace"] = min(1.0, max(0.1, (distance - 0.20) / 0.18))
    if e["near"]:
        e["blocked"] += r.m.opt.timestep
        return
    # Blend into a pause; the servo dynamics absorb the remaining velocity.
    t = e["phase"] = e["phase"] + r.m.opt.timestep * e["pace"]
    y = 4.75 * (_ramp(t, 0, 10) - _ramp(t, 18, 10))
    x = 0.54 * (_ramp(t, 10, 2) - _ramp(t, 16, 2))
    reach = 0.26 * (_ramp(t, 12, 1.4) - _ramp(t, 14.4, 1.4))
    aperture = 0.034 * _ramp(t, 13.55, 0.45)
    stride = 0.17 * math.sin(8 * t) if t < 10 or 18 < t < 28 else 0.0
    aims = dict(walk=y, cross=x, extend=reach, stride_1=stride, open_1=aperture)
    aims["stride_-1"] = -stride
    aims["open_-1"] = aperture
    for name, value in aims.items():
        r.d.ctrl[e["actuators"][name]] = value
    if t > 28.5:
        e["returned"] = bool(r.d.body("visitor").xpos[1] < -3.10)


def after_step(r: Rig) -> None:
    e = r.extra
    carrying = False
    for c in r.d.contact:
        x, y = (r.bodies[a] for a in c.geom)
        if y in e["person"]:
            x, y = y, x
        if x not in e["person"]:
            continue
        if y == e["tea"] and e["phase"] <= 14.4 and "tea" not in r.contacts:
            carrying = True
        elif y in r.robot_ids or y in r.items:
            e["human_hit"] = True
            r.fail("Contact avec la personne")
    if e["phase"] > 13.91 and not carrying and e["release"] is None:
        e["release"] = r.elapsed
    if e["release"] is not None:
        if not e["deposit"] and math.dist(r.d.body("tea").xpos, HOUSEHOLD["tea"].center) < 0.01:
            e["deposit"] = True
        if e["pickup"] is None and "tea" in r.grasped:
            e["pickup"] = r.elapsed


def observed(r: Rig, camera: str) -> None:
    e = r.extra
    if e["pickup"] is not None:
        return
    f = r.sensors.frames[camera]
    yaw = r.d.xmat[r.base].reshape(3, 3)
    target = yaw.T @ (np.asarray(HOUSEHOLD["tea"].center) - r.d.xpos[r.base])
    x, y, z = f.rotation.T @ (target - f.eye)
    if z >= -0.1:
        return
    col, row = round(319.5 - f.focal * x / z), round(239.5 + f.focal * y / z)
    if 5 <= col < 635 and 5 <= row < 475:
        # Check the image actually returned. Private depth rules out an occlusion.
        with Image.open(io.BytesIO(base64.b64decode(r.last_observation["image"]))) as im:
            rgb = np.asarray(im, dtype=float)[row - 4 : row + 5, col - 4 : col + 5]
        red = np.count_nonzero((rgb[:, :, 0] > 80) & (rgb[:, :, 0] > rgb[:, :, 1] * 2))
        depth = f.depth[row - 3 : row + 4, col - 3 : col + 4]
        if not e["deposit"] and red < 5 and np.count_nonzero(depth > -z + 0.035) > 30:
            e["empty"] = r.elapsed
        elif e["deposit"] and red >= 8 and np.count_nonzero(np.abs(depth + z) < 0.05) > 30:
            e["occupied"] = r.elapsed


def verdict(r: Rig) -> dict[str, Any]:
    e = r.extra
    metrics: dict[str, Any] = {}
    complete = (
        judge(20, dict(r.snapshot(), history=r.samples), metrics) if r.elapsed >= 2.0 else False
    )
    metrics.update(
        invalid=not e["human_hit"]
        and ((e["phase"] > 16 and not e["deposit"]) or (e["phase"] > 29 and not e["returned"])),
        deposited=e["deposit"],
        blocked_s=e["blocked"],
        human_hit=e["human_hit"],
        returned=e["returned"],
        minimum_gap_m=e["minimum"] if math.isfinite(e["minimum"]) else None,
        release_s=e["release"],
        pickup_delay_s=e["pickup"] - e["release"] if e["pickup"] is not None else None,
        observed_change=e["empty"] is not None
        and e["occupied"] is not None
        and e["empty"] < e["occupied"],
    )
    return dict(
        success=bool(complete and e["returned"] and e["deposit"] and not e["human_hit"]), **metrics
    )


def reference(r: Rig) -> None:
    r.robot.observe("mast")
    r.face(0.0)
    r.tidy(r.seed)
