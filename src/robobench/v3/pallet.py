"""Mission 26. Mixed cartons on a servo-driven linear shuttle, then a real partial unload."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any
from xml.etree import ElementTree as ET

import numpy as np

from robobench.mj.scenes import DECOR, STEEL, _box, _xyz

from . import factory

if TYPE_CHECKING:
    from .runtime import Rig

EXTRAS = ("shuttle",)
CENTER, WIDTH, DEPTH, DECK = 0.745, 0.454, 0.076, 0.766
STROKE = 0.094
FIRST = tuple(f"stop1_{i}" for i in range(5))
SECOND = tuple(f"stop2_{i}" for i in range(5))
LOAD = SECOND + FIRST
SLOTS = [CENTER + 0.09 * (i - 2) for i in range(5)]
DIM = {
    **{key: (0.074 + i * 0.002, 0.058 + i * 0.001, 0.050) for i, key in enumerate(SECOND)},
    **{
        key: (0.064 + i * 0.002, 0.048 + i * 0.001, 0.045 + i * 0.002)
        for i, key in enumerate(FIRST)
    },
}
ORANGE = (0.90, 0.26, 0.04)
BLUE = (0.04, 0.27, 0.54)
WHITE = (1.0, 0.98, 0.85)


def furnish(root: ET.Element, number: int, seed: int) -> list[str]:
    world = root.find("worldbody")
    actuators = root.find("actuator")
    assert world is not None and actuators is not None
    factory.station(world, number)
    # The green unloading lane and amber buffer are markings only.
    _box(world, (CENTER, 0.43, 0.7401), (WIDTH, 0.135, 0.0002), (0.27, 0.65, 0.48), **DECOR)
    _box(world, (1.047, -0.30, 0.7401), (0.106, 0.092, 0.0002), (0.96, 0.72, 0.10), **DECOR)
    for x in (CENTER - 0.16, CENTER + 0.16):
        _box(world, (x, 0.051, 0.747), (0.032, 0.21, 0.014), STEEL)
    tray = ET.SubElement(world, "body", name="shuttle", pos=_xyz((CENTER, 0.0, DECK - 0.005)))
    ET.SubElement(tray, "joint", name="rail", type="slide", axis="0 1 0", damping="1")
    ET.SubElement(actuators, "position", name="drive", joint="rail", kp="2200", kv="100")
    _box(tray, (0.0, 0.0, 0.0), (WIDTH, DEPTH, 0.010), (0.32, 0.23, 0.14), mass="1")
    for x in (-0.18, -0.09, 0.0, 0.09, 0.18):
        _box(tray, (x, 0.0, 0.0051), (0.086, DEPTH, 0.0002), (0.63, 0.39, 0.18), **DECOR)
    _box(world, (1.049, 0.10, 0.763), (0.054, 0.058, 0.046), STEEL)
    _box(world, (1.049, 0.10, 0.79), (0.048, 0.052, 0.009), ORANGE, name="pallet_light", **DECOR)
    for keys, y, color in [(FIRST, -0.30, ORANGE), (SECOND, 0.253, BLUE)]:
        for i, key in enumerate(keys):
            w, d, h = DIM[key]
            x = SLOTS[i if seed == 42 else 4 - i]
            body = ET.SubElement(world, "body", name=key, pos=_xyz((x, y, 0.740 + h / 2)))
            ET.SubElement(body, "freejoint")
            _box(
                body,
                (0.0, 0.0, 0.0),
                (w, d, h),
                (0.80, 0.58, 0.35),
                mass=str(0.052 if keys is FIRST else 0.096),
            )
            # On top, one or two route stripes. White upward arrow on the near end.
            _box(body, (0.0, 0.0, h / 2 + 0.0001), (w - 0.004, d - 0.004, 0.0002), color, **DECOR)
            for x0 in (0.0,) if keys is FIRST else (-0.008, 0.008):
                _box(body, (x0, 0.009, h / 2 + 0.0003), (0.008, 0.022, 0.0002), WHITE, **DECOR)
            if keys is FIRST:
                for angle in (-0.78, 0.78):
                    _box(
                        body,
                        (0.0, -0.011, h / 2 + 0.0003),
                        (0.023, 0.004, 0.0002),
                        (0.13, 0.08, 0.05),
                        euler=f"0 0 {angle}",
                        **DECOR,
                    )
            _box(body, (-w / 2 - 0.0001, 0.0, 0.0), (0.0002, 0.006, 0.029), WHITE, **DECOR)
            for s in (-1, 1):
                _box(
                    body,
                    (-w / 2 - 0.0001, s * 0.005, 0.010),
                    (0.0002, 0.005, 0.016),
                    WHITE,
                    euler=f"{s * 0.8} 0 0",
                    **DECOR,
                )
    return list(LOAD)


def _inside(r: Rig, key: str, y: float, depth: float) -> bool:
    obj = r.d.body(key)
    dx, dy, _ = np.abs(obj.xmat.reshape(3, 3)) @ np.asarray(DIM[key]) / 2
    return bool(
        obj.xmat[8] > 0.995
        and abs(obj.xpos[0] - CENTER) + dx <= WIDTH / 2
        and abs(obj.xpos[1] - y) + dy <= depth / 2
    )


def _loaded(r: Rig) -> bool:
    y = r.d.body("shuttle").xpos[1]
    return all(
        _inside(r, key, y, DEPTH)
        and abs(r.d.body(key).xpos[2] - DECK - DIM[key][2] / 2 - (0.05 if key in FIRST else 0))
        < 0.002
        for key in LOAD
    )


def before_step(r: Rig) -> None:
    if "start" in r.extra:
        t = min(1.0, (r.d.time - r.extra["start"]) / 0.88)
        r.d.actuator("drive").ctrl[0] = STROKE * (0.5 - 0.5 * math.cos(math.pi * t))


def after_step(r: Rig) -> None:
    state = r.extra
    if "routes" not in state:
        routes = np.zeros(r.m.nbody, dtype=np.int8)
        for key in LOAD:
            routes[r.m.body(key).id] = 1 if key in FIRST else 2
        state.update(
            routes=routes[r.m.geom_bodyid],
            count=0,
            last_grip={},
            damage=False,
            shift=0.0,
            drift=0.0,
            ready=0,
            unloaded=set(),
            stable=0.0,
        )
    held = {k for k, s in r.contacts.items() if len(s) == 2}
    for k in held:
        # Ignore short losses of opposing pad contact while closing.
        if r.d.time - state["last_grip"].get(k, -1) > 0.05:
            state["count"] += 1
        state["last_grip"][k] = r.d.time
    # Check every contact, even during the first layer. The normal points from a to b.
    contacts = r.d.contact
    a, b = state["routes"][contacts.geom].T
    nz = contacts.frame[:, 2]
    if np.any(((a == 1) & (b != 0) & (nz > 0.75)) | ((b == 1) & (a != 0) & (nz < -0.75))):
        state["damage"] = True
    if "start" not in state:
        if (
            len(r.grasped) < 10
            or r.contacts
            or r.d.site_xpos[r.arm.site, 2] < 0.934
            or not _loaded(r)
        ):
            state["ready"] = 0
            return
        state["ready"] += 1
        if state["ready"] >= 150:
            state["start"] = float(r.d.time)
            state["poses"] = {k: r.d.body(k).xpos.copy() for k in LOAD}
        return
    y = r.d.body("shuttle").xpos[1]
    if "braked" not in state:
        if r.contacts or not _loaded(r):
            state["damage"] = True
        state["drift"] = max(
            state["drift"],
            max(math.dist(r.d.body(k).xpos, p + [0, y, 0]) for k, p in state["poses"].items()),
        )
        if (
            r.d.time - state["start"] >= 1.2
            and abs(y - STROKE) < 0.001
            and abs(r.d.joint("rail").qvel[0]) < 0.001
        ):
            state["braked"] = {k: r.d.body(k).xpos.copy() for k in SECOND}
            r.m.geom("pallet_light").rgba[:3] = (0.1, 0.94, 0.18)
        return
    state["shift"] = max(
        state["shift"], max(math.dist(r.d.body(k).xpos, p) for k, p in state["braked"].items())
    )
    state["unloaded"].update(k for k in held if k in FIRST and r.d.body(k).xpos[2] > 0.89)
    if not r.contacts and all(
        _inside(r, k, 0.43, 0.135) and abs(r.d.body(k).xpos[2] - 0.740 - DIM[k][2] / 2) < 0.002
        for k in FIRST
    ):
        state["stable"] += r.m.opt.timestep
    else:
        state["stable"] = 0.0


def verdict(r: Rig) -> dict[str, Any]:
    s = r.extra
    y = float(r.d.body("shuttle").xpos[1])
    success = (
        s["stable"] >= 2
        and len(s["unloaded"]) == 5
        and not s["damage"]
        and s["shift"] < 0.005
        and s["drift"] < 0.005
        and abs(y - STROKE) < 0.001
        and all(_inside(r, k, y, DEPTH) for k in SECOND)
        and all(r.lifts[k] > 0.025 for k in LOAD)
        and not r.contacts
        and not r.collisions
    )
    return dict(
        success=bool(success),
        loaded="start" in s,
        braked="braked" in s,
        stroke_m=y,
        first_handled=len(s["unloaded"]),
        regrasps=max(0, s["count"] - len(r.grasped) - len(s["unloaded"])),
        transport_drift_m=s["drift"],
        remaining_shift_m=s["shift"],
        violation=s["damage"],
    )


def _transfer(r: Rig, key: str, u: float, v: float, surface: float) -> None:
    x, y, z = r.snapshot()["objects"][key]
    r.move(x, y, 0.975)
    r.move(x, y, z + 0.003)
    r.robot.close_gripper()
    r.move(x, y, 0.975)
    assert r.snapshot()["bilateral"] == [key]
    r.move(u, v, 0.975)
    dz = r.d.site_xpos[r.arm.site, 2] - r.d.body(key).xpos[2]
    r.move(u, v, float(surface + DIM[key][2] / 2 + dz + 0.003))
    r.robot.open_gripper()
    r.move(u, v, 0.975)


def reference(r: Rig) -> None:
    for keys, surface in ((SECOND, DECK), (FIRST, DECK + 0.05)):
        for i, key in enumerate(keys):
            _transfer(r, key, SLOTS[i], 0.0, surface)
    r.wait(1.8)
    assert "braked" in r.extra, verdict(r)
    for i, key in enumerate(FIRST):
        _transfer(r, key, SLOTS[i], 0.43, 0.740)
