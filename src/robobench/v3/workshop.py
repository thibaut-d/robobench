"""Mission 28. Free three-part stands, interchangeable fixtures and in-place inspection."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any
from xml.etree import ElementTree as ET

from robobench.mj.scenes import DECOR, STEEL, _box, _xyz
from robobench.mj.tidy import _line
from robobench.scenes import V

from . import factory

if TYPE_CHECKING:
    from .runtime import Rig

TABLE = 0.740
STATION = 0.755
RACK = {"A": 0.515, "B": 0.988}
SERIES = "ABBBAA"
PARTS = ("base", "back", "lip")
HEIGHT = {"base": 0.038, "back": 0.058, "lip": 0.051, "jig": 0.038}
GAP = {"A": 0.010, "B": 0.016}
JIG = {"A": 0.098, "B": 0.108}
COLOR = {"A": (0.08, 0.51, 0.56), "B": (0.52, 0.25, 0.78)}
BACK = (0.11, 0.70, 0.85)
LIP = (0.96, 0.52, 0.11)
RED = (0.89, 0.12, 0.08)
GREEN = (0.15, 0.84, 0.30)
BUILT = ["A0", "B0", "B1", "B2", "A1", "A2"]
XS = [0.501 + 0.111 * i for i in range(6)]
OUTPUT = 0.415
OUTPUT_ORDER = ("A0", "A1", "A2", "B1", "B2", "B0")


def _holder(parent: ET.Element, series: str, fixture: bool) -> None:
    """The origin lies on the bottom. Two keyways retain the inserts by contact only."""
    length = JIG[series]
    color = COLOR[series]

    def solid(x: float, y: float, z: float, w: float, d: float, h: float, mass: float) -> None:
        _box(parent, (x, y, z), (w, d, h), color, mass=str(mass), solref=".005 1")

    if fixture:
        solid(0, 0, 0.019, length + 0.018, 0.062, 0.038, 0.12)
        for side in (-1, 1):
            solid(side * (length / 2 + 0.005), 0, 0.042, 0.006, 0.062, 0.008, 0.003)
            for s in (-1, 1):
                solid(side * 0.031, s * 0.036, 0.037, 0.021, 0.005, 0.018, 0.002)
        return
    solid(0, 0, 0.01, length, 0.065, 0.020, 0.071)
    gap = GAP[series]
    # 20 mm thick inserts have 1.5 mm clearance at each end of the channel.
    mid = gap - 0.003
    outer = length / 2 - mid / 2 - 0.023
    solid(0, 0, 0.029, mid, 0.043, 0.018, 0.004)
    for s in (-1, 1):
        solid(s * (length - outer) / 2, 0, 0.029, outer, 0.043, 0.018, 0.009)
        solid(0, s * 0.027, 0.029, length, 0.011, 0.018, 0.008)


def _body(world: ET.Element, name: str, p: V) -> ET.Element:
    part = ET.SubElement(world, "body", name=name, pos=_xyz(p))
    ET.SubElement(part, "freejoint")
    return part


def furnish(root: ET.Element, number: int, seed: int) -> list[str]:
    world = root.find("worldbody")
    assert world is not None
    factory.station(world, number)
    names = []
    for i, uid in enumerate(("A0", "A1", "A2", "B0", "B1", "B2")):
        series = uid[0]
        x = XS[i]
        for kind, y in zip(PARTS, (-0.410, -0.20, 0.20), strict=True):
            name = kind + uid
            names.append(name)
            part = _body(world, name, (x, y, TABLE))
            if kind == "base":
                _holder(part, series, False)
            else:
                h = HEIGHT[kind]
                _box(
                    part,
                    (0.0, 0.0, h / 2),
                    (0.020, 0.040, h),
                    BACK if kind == "back" else LIP,
                    mass=".031",
                    solref=".005 1",
                )
                for sign in (-1, 1):
                    _box(world, (x + sign * 0.017, y, TABLE + 0.007), (0.006, 0.060, 0.014), STEEL)
        zone = COLOR["A" if i < 3 else "B"] if i != 5 else RED
        _box(world, (x, OUTPUT, TABLE + 0.0001), (0.094, 0.128, 0.0002), zone, **DECOR)
    for series, x in RACK.items():
        name = "jig" + series
        names.append(name)
        _holder(_body(world, name, (x, 0.0, TABLE)), series, True)
        _box(world, (x, 0.0, TABLE + 0.0001), (0.137, 0.124, 0.0002), COLOR[series], **DECOR)
    _box(world, (STATION, 0.0, TABLE + 0.0001), (0.135, 0.124, 0.0002), STEEL, **DECOR)
    # Inspection and priority signals. Geometry is visual and never blocks the gripper.
    for y, name, color in ((-0.09, "quality", STEEL), (0.09, "order", COLOR["A"])):
        _box(world, (STATION, y, TABLE + 0.0005), (0.108, 0.038, 0.001), color, name=name, **DECOR)
    for series, s in (("A", 1), ("B", -1)):
        y = 0.20 * s
        _box(world, (1.135, y, 0.846), (0.012, 0.277, 0.212), COLOR[series])
        _box(world, (1.128, y, 0.899), (0.001, 0.205, 0.064), (1.0, 1.0, 1.0), **DECOR)
        _line(world, series, 1.128, 1, y, 0.899, 0.058)
        # Tally the requested number of accepted stands for each series.
        for i in range(3 if series == "A" else 2):
            _box(
                world, (1.126, y - 0.049 - 0.019 * i, 0.899), (0.001, 0.009, 0.031), STEEL, **DECOR
            )
        _box(world, (1.128, y, 0.78), (0.001, 0.191, 0.025), STEEL, **DECOR)
        for sign, h, color in ((1, 0.071, BACK), (-1, 0.043, LIP)):
            _box(
                world,
                (1.128, y + sign * (0.022 + GAP[series]), 0.792 + h / 2),
                (0.001, 0.031, h),
                color,
                **DECOR,
            )
    return names


def _placed(r: Rig, key: str, x: float, y: float, z: float, tolerance: float = 0.005) -> bool:
    body = r.d.body(key)
    return bool(
        math.dist(body.xpos[:2], (x, y)) < tolerance
        and abs(body.xpos[2] - z) < 0.0015
        and body.xmat[8] > 0.997
        and body.xmat[0] > 0.996
    )


def _insert(r: Rig, uid: str, kind: str) -> str:
    """Same-coloured inserts are interchangeable. Lock the pair only after inspection."""
    if uid in r.extra["pairs"]:
        return str(r.extra["pairs"][uid][kind])
    origin = r.d.body("base" + uid).xpos
    return min((kind + k for k in BUILT), key=lambda name: math.dist(r.d.body(name).xpos, origin))


def _fits(r: Rig, uid: str) -> bool:
    series = uid[0]
    base = r.d.body("base" + uid)
    rotation = base.xmat.reshape(3, 3)
    gap = GAP[series]
    edges = []
    for kind, sign in (("back", 1), ("lip", -1)):
        insert = r.d.body(_insert(r, uid, kind))
        u, v, w = rotation.T @ (insert.xpos - base.xpos)
        angle = rotation.T @ insert.xmat.reshape(3, 3)
        if (
            abs(w - 0.020) > 0.0015
            or abs(v) > 0.002
            or abs(u - sign * (0.010 + gap / 2)) > 0.002
            or angle[2, 2] < 0.996
        ):
            return False
        # Narrowest clearance along the virtual gauge's vertical insertion path.
        edges.append(
            min(sign * (u + angle[0, 2] * h) for h in (0.018, HEIGHT[kind]))
            - 0.010 * abs(angle[0, 0])
            - 0.020 * abs(angle[0, 1])
        )
    return bool(sum(edges) >= gap - 0.003)


def after_step(r: Rig) -> None:
    s = r.extra
    if not s:
        s.update(
            last_grip={},
            pairs={},
            started=set(),
            count=0,
            done=[],
            current=None,
            failed=False,
            changes=[],
            accepted_at=None,
            stable=0.0,
            next=0.0,
        )
    held = {k for k, sides in r.contacts.items() if len(sides) == 2}
    for k in held:
        if r.d.time - s["last_grip"].get(k, -1) > 0.05:
            s["count"] += 1
        s["last_grip"][k] = r.d.time
    if r.d.time < s["next"]:
        return
    s["next"] = r.d.time + 0.019
    for uid in s["done"]:
        if not _fits(r, uid):
            s["failed"] = True
    count = len(s["done"])
    if count == 6:
        if not r.contacts and all(_sorted(r, uid, idx) for idx, uid in enumerate(s["done"])):
            s["stable"] += 0.020
        else:
            s["stable"] = 0.0
        return
    expected = SERIES[count]
    if s["current"] is not None:
        uid = s["current"]
        if not _fits(r, uid):
            s["failed"] = True
        if "base" + uid in held and r.d.body("base" + uid).xpos[2] > 0.838:
            s["carried"] = True
        if not r.contacts and s["carried"] and _sorted(r, uid, count):
            s["done"].append(uid)
            s["current"] = None
            r.m.geom("quality").rgba[:3] = STEEL
            if count in (0, 3):
                s["accepted_at"] = r.elapsed
        return
    for uid in BUILT:
        if uid in s["done"] or not _placed(r, "base" + uid, STATION, 0.0, TABLE + 0.038):
            continue
        if uid[0] != expected:
            s["failed"] = True
        if not _placed(r, "jig" + expected, STATION, 0.0, TABLE):
            continue
        if not _placed(
            r,
            "jig" + ("A" if expected == "B" else "B"),
            RACK["A" if expected == "B" else "B"],
            0.0,
            TABLE,
            0.012,
        ):
            continue
        if s["accepted_at"] is not None:
            s["changes"].append(r.elapsed - s["accepted_at"])
            s["accepted_at"] = None
        if not r.contacts and all(
            math.dist(r.d.body(_insert(r, uid, kind)).xpos, r.d.body("base" + uid).xpos) > 0.06
            for kind in ("back", "lip")
        ):
            s["started"].add(uid)
        if r.contacts or r.d.site_xpos[r.arm.site, 2] < 0.946 or not _fits(r, uid):
            continue
        if uid not in s["started"]:
            s["failed"] = True
        s["pairs"][uid] = {kind: _insert(r, uid, kind) for kind in ("back", "lip")}
        s["current"] = uid
        s["carried"] = False
        r.m.geom("quality").rgba[:3] = RED if count == 1 else GREEN
        if count in (0, 3):
            r.m.geom("order").rgba[:3] = COLOR[SERIES[count + 1]]


def _sorted(r: Rig, uid: str, idx: int) -> bool:
    slots = range(3) if uid[0] == "A" else ((5,) if idx == 1 else (3, 4))
    return any(_placed(r, "base" + uid, XS[i], OUTPUT, TABLE, 0.009) for i in slots)


def verdict(r: Rig) -> dict[str, Any]:
    s = r.extra
    ok = (
        s["stable"] >= 2
        and not s["failed"]
        and len(s["changes"]) == 2
        and all(r.lifts[k] > 0.025 for k in r.lifts)
        and not r.contacts
        and not r.collisions
    )
    return dict(
        success=bool(ok),
        sequence=s["done"],
        inspection=s["current"],
        accepted=len(s["done"]) - int(len(s["done"]) >= 2),
        isolated=len(s["done"]) >= 2,
        changeover_s=s["changes"],
        violation=s["failed"],
        regrasps=max(0, s["count"] - 29),
    )


def _transfer(r: Rig, key: str, u: float, v: float, z: float) -> None:
    x, y, a = r.snapshot()["objects"][key]
    pinch = 0.035 if key.startswith("base") else 0.025
    if key.startswith(("back", "lip")):
        pinch = HEIGHT["back" if key.startswith("back") else "lip"] - 0.010
    r.move(x, y, 0.986)
    r.move(x, y, a + pinch)
    r.robot.close_gripper()
    r.move(x, y, 0.986)
    assert key in r.snapshot()["bilateral"], key
    r.move(u, v, 0.986)
    dx, dy, dz = r.d.site_xpos[r.arm.site] - r.d.body(key).xpos
    r.move(float(u + dx), float(v + dy), float(z + dz + 0.0017))
    r.robot.open_gripper()
    r.move(float(u + dx), float(v + dy), 0.986)


def reference(r: Rig) -> None:
    old = None
    for uid in BUILT:
        series = uid[0]
        if series != old:
            if old:
                _transfer(r, "jig" + old, RACK[old], 0.0, TABLE)
            _transfer(r, "jig" + series, STATION, 0.0, TABLE)
            old = series
        x, y, z = r.snapshot()["objects"]["jig" + series]
        _transfer(r, "base" + uid, x, y, z + 0.038)
        for kind, sign in (("back", 1), ("lip", -1)):
            x, y, z = r.snapshot()["objects"]["base" + uid]
            _transfer(r, kind + uid, x + sign * (0.010 + GAP[series] / 2), y, z + 0.020)
        r.wait(0.2)
        assert r.extra["current"] == uid, verdict(r)
        _transfer(r, "base" + uid, XS[OUTPUT_ORDER.index(uid)], OUTPUT, TABLE)
        r.wait(0.2)
        assert uid in r.extra["done"], verdict(r)
