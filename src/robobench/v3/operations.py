"""Nursery, machine feeding, table setting and order picking. Private references."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any
from xml.etree import ElementTree as ET

import numpy as np

from robobench.mj.scenes import DECOR, STEEL, TRIM, WOOD, _box, _table, _xyz
from robobench.mj.tidy import _line
from robobench.scenes import V

if TYPE_CHECKING:
    from robobench.v3.runtime import Rig

ZERO = (0.0, 0.0, 0.0)
ORANGE = (0.97, 0.36, 0.04)
BLUE = (0.03, 0.36, 0.88)
GREEN = (0.06, 0.55, 0.14)
RED = (0.88, 0.06, 0.02)
DARK = (0.085, 0.12, 0.15)
WHITE = (0.98, 0.98, 0.98)
DESK = 1.04
DRIVE = 0.24
COFFEE = ("cup0", "jar0", "cup1", "jar1")
CROP = ("pot0", "pot1", "pot2", "pot3")
NEIGHBORS = ("side0", "side1")
PITCH = 0.20


def _body(world: ET.Element, key: str, p: V, yaw: float = 0.0) -> ET.Element:
    q = f"{math.cos(yaw / 2)} 0 0 {math.sin(yaw / 2)}"
    body = ET.SubElement(world, "body", name=key, pos=_xyz(p), quat=q)
    ET.SubElement(body, "freejoint")
    return body


def _disk(
    body: ET.Element,
    pos: V,
    radius: float,
    length: float,
    color: V,
    axis: str = "0 0 1",
    mass: float = 0.0,
    name: str = "",
) -> None:
    props = {"mass": str(mass)} if mass else DECOR
    ET.SubElement(
        body,
        "geom",
        props,
        type="cylinder",
        pos=_xyz(pos),
        size=f"{radius} {length / 2}",
        rgba=_xyz(color) + " 1",
        zaxis=axis,
        name=name,
    )


def _nursery(w: ET.Element) -> list[str]:
    _table(w, 0, 0.79, 0.70, 1.20)
    for i, key in enumerate((*CROP, *NEIGHBORS)):
        x, y = (0.55, (i - 1.5) * 0.135) if i < 4 else (0.70, (-1) ** i * 0.42)
        body = _body(w, key, (x, y, 0.765))
        _box(body, ZERO, (0.078, 0.05, 0.05), ORANGE if i < 4 else DARK, mass=".064")
        _box(body, (0.0, 0.0, 0.025), (0.075, 0.049, 0.001), (0.21, 0.10, 0.03), **DECOR)
        # Exposed stem on one side of the plug, real contact geometry.
        _disk(body, (0.031, 0.0, 0.041), 0.003, 0.032, GREEN, mass=0.001, name=f"stem_{key}")
        for sign in (-1, 1):
            ET.SubElement(
                body,
                "geom",
                DECOR,
                type="ellipsoid",
                pos=f".031 {sign * 0.012} .055",
                size=".009 .019 .005",
                rgba=".1 .68 .12 1",
                euler=f"{sign * 15} 0 0",
            )
        for sign in (-1, 1):
            _box(
                body,
                (sign * 0.039, 0.0, 0.008),
                (0.001, 0.05, 0.010),
                WHITE if i < 4 else DARK,
                **DECOR,
            )
    # Front elevation of the plan: a half-pitch offset to the right in the far row.
    _box(w, (1.107, -0.25, 0.913), (0.014, 0.456, 0.346), WHITE)
    for x, y in ((0.0, 0.0), (0.0, 1.0), (1.0, -0.5), (1.0, 0.5)):
        _disk(
            w, (1.098, -0.25 + (y - 0.25) * 0.153, 0.881 + x * 0.153), 0.026, 0.005, ORANGE, "1 0 0"
        )
    # Both the printed scale and the 1 cm ticks on the bench have a long tick every 10 cm.
    for i in range(101):
        h = 0.034 if i % 10 == 0 else 0.015 if i % 5 == 0 else 0.008
        _box(w, (0.442 + h / 2, 0.50 - i * 0.01, 0.7401), (h, 0.002, 0.0002), DARK, **DECOR)
    for i in range(21):
        h = 0.027 if i % 10 == 0 else 0.016 if i % 5 == 0 else 0.009
        _box(w, (1.098, -0.185 - (i - 10) * 0.00765, 0.803), (0.002, 0.003, h), DARK, **DECOR)
    # Numerals and unit are geometry on the card, never returned as text.
    for j, digit in enumerate(("111101001111100100111", "111101101101101101111")):
        for i, bit in enumerate(digit):
            if bit == "1":
                _box(
                    w,
                    (1.098, -0.291 - j * 0.037 - (i % 3) * 0.008, 0.806 - (i // 3 - 3) * 0.009),
                    (0.002, 0.008, 0.009),
                    DARK,
                    **DECOR,
                )
    _line(w, "CM", 1.099, 1, -0.415, 0.806, 0.078)
    return [*CROP, *NEIGHBORS]


def _feed(w: ET.Element) -> list[str]:
    _table(w, 0, 0.79, 0.70, 1.2)
    for s in (-1, 1):
        _box(w, (0.56, s * 0.204, 0.754), (0.23, 0.008, 0.028), STEEL)
        _box(w, (0.56 + s * 0.112, 0.0, 0.754), (0.008, 0.408, 0.028), STEEL)
    _box(w, (0.56, 0.36, 0.7401), (0.216, 0.242, 0.0002), TRIM, **DECOR)
    # Axles have two round journals, twin milled grip flats and one coloured shoulder.
    # The upper axle spans both lower pieces. Its shoulder is initially towards -Y.
    for key, p, yaw in (
        ("short", (0.56, 0.073, 0.765), 0.0),
        ("spare", (0.56, -0.073, 0.765), 0.0),
        ("long", (0.56, 0.0, 0.812), -math.pi / 2),
    ):
        body = _body(w, key, p, yaw)
        _box(body, ZERO, (0.076, 0.046, 0.044), (0.54, 0.63, 0.74), mass=".033")
        for side in (-1, 1):
            _disk(body, (0.060 * side, 0.0, 0.0), 0.025, 0.044, STEEL, "1 0 0", 0.018)
        _disk(
            body,
            (0.087, 0.0, 0.0),
            0.022 if key == "long" else 0.017,
            0.010,
            ORANGE if key == "long" else BLUE,
            "1 0 0",
            0.005,
        )
        _disk(body, (0.071, 0.0, 0.0), 0.0252, 0.020, ORANGE if key == "long" else BLUE, "1 0 0")
    for i, y in enumerate((0.155, -0.155)):
        for end in (-1, 1):
            for side in (-1, 1):
                # Rotate 30 degrees around X. Each bearing must sit on both flanks.
                _box(
                    w,
                    (0.868 + end * 0.059, y + side * 0.023, 0.759),
                    (0.019, 0.053, 0.008),
                    STEEL,
                    name=f"vee_{i}_{end}_{side}",
                    quat=f".965925826 {side * 0.258819045} 0 0",
                )
        _box(w, (0.97, y, 0.777), (0.010, 0.102, 0.074), ORANGE if i == 0 else BLUE)
        _box(w, (0.868, y, 0.741), (0.186, 0.106, 0.002), TRIM, **DECOR)
        _box(w, (0.868, y, 0.7425), (0.15, 0.021, 0.001), DARK, **DECOR)
        _box(w, (0.948, y, 0.7425), (0.015, 0.043, 0.001), ORANGE if i == 0 else BLUE, **DECOR)
    return ["short", "spare", "long"]


def _desk(w: ET.Element) -> None:
    for i, side in enumerate((1, -1)):
        _table(w, i, DESK * side, 0.76, 1.24)


def _coffee(w: ET.Element, seed: int) -> list[str]:
    _table(w, 0, DESK, 0.76, 1.24)
    tilt = math.radians(15 if seed == 43 else 0)
    layout = ET.SubElement(
        w,
        "body",
        name="dining_table",
        pos=f"{-DESK} 0 0",
        quat=f"{math.cos(tilt / 2)} 0 0 {math.sin(tilt / 2)}",
    )
    _table(layout, 1, 0.0, 0.76, 1.24)
    for i, name in enumerate(COFFEE):
        y = (1.5 - i) * 0.205
        cup = name.startswith("cup")
        body = _body(w, name, (0.91, y, 0.774), math.pi * (i // 2) + tilt)
        color = BLUE if cup else ORANGE
        _disk(body, ZERO, 0.028, 0.068, color, mass=0.065)
        _disk(body, (0.0, 0.0, 0.034), 0.025, 0.001, DARK)
        _disk(body, (0.0, 0.0, 0.0347), 0.023, 0.001, TRIM)
        if cup:
            for z in (-0.019, 0.019):
                _box(body, (0.042, 0.0, z), (0.034, 0.009, 0.008), BLUE, mass=".002")
            _box(body, (0.058, 0.0, 0.0), (0.008, 0.009, 0.045), BLUE, mass=".002")
    for s in (-1, 1):
        _box(layout, (0.0, s * 0.84, 0.44), (0.38, 0.38, 0.04), STEEL)
        _box(layout, (0.0, s * 0.84, 0.21), (0.065, 0.065, 0.42), WOOD)
        _box(layout, (0.0, s * 1.01, 0.67), (0.38, 0.04, 0.46), WOOD)
        _box(layout, (0.0, s * 0.374, 0.7401), (0.55, 0.29, 0.0002), TRIM, **DECOR)
    # Overhead illustration on a card, seen from the seated person's viewpoint.
    _box(w, (1.39, 0.0, 0.95), (0.015, 0.462, 0.42), WHITE)
    for y, c in [(-0.10, BLUE), (0.10, ORANGE)]:
        _disk(w, (1.379, y, 0.95), 0.055, 0.009, c, "1 0 0")
        _disk(w, (1.373, y, 0.95), 0.04, 0.005, TRIM, "1 0 0")
    for dz in (-0.026, 0.026):
        _box(w, (1.371, -0.17, 0.95 + dz), (0.006, 0.057, 0.010), BLUE, **DECOR)
    _box(w, (1.371, -0.20, 0.95), (0.006, 0.010, 0.052), BLUE, **DECOR)
    return list(COFFEE)


def furnish(root: ET.Element, number: int, seed: int) -> list[str]:
    w = root.find("worldbody")
    assert w is not None
    if number == 20:
        return _nursery(w)
    if number == 21:
        return _feed(w)
    if number == 22:
        return _coffee(w, seed)
    if number == 25:
        return _orders(w, seed)
    raise ValueError(number)


def _take(r: Rig, key: str, height: float = 0.0, side: bool = False) -> None:
    x, y, z = r.snapshot()["objects"][key]

    def move(z: float) -> None:
        if side:
            h = math.sqrt(0.5)
            r.robot.move_arm(x, y, z, [0, h, h, 0], "robot")
        else:
            r.move(x, y, z)

    move(1.0)
    move(z + height)
    r.robot.close_gripper()
    move(1.0)
    assert r.snapshot()["bilateral"] == [key], (key, r.snapshot())


def _place(r: Rig, key: str, x: float, y: float, z: float, pitch: float = 0.0) -> None:
    r.move(x, y, 1.0, pitch)
    offset = float(r.d.site_xpos[r.arm.site, 2] - r.d.xpos[r.m.body(key).id, 2])
    r.move(x, y, z + offset + 0.004, pitch)
    r.robot.open_gripper()
    r.move(x, y, 1.0, pitch)


def _drive(r: Rig, returning: bool) -> None:
    r.robot.move_arm_to_pose("stow")
    r.robot.move_backward(DRIVE)
    r.face(0.0 if returning else math.pi)
    r.robot.move_forward(DRIVE)


def reference(r: Rig) -> None:
    if r.number == 20:
        for i, k in enumerate(CROP):
            _take(r, k, 0.005)
            _place(r, k, 0.69 + 0.2 * (i // 2), 0.16 - 0.20 * (i % 2) - 0.10 * (i // 2), 0.765)
    elif r.number == 21:
        _take(r, "long", side=True)
        _place(r, "long", 0.868, 0.155, 0.782)
        _take(r, "short")
        _place(r, "short", 0.868, -0.155, 0.782)
    elif r.number == 22:
        r.robot.move_forward(DRIVE)
        for i, k in enumerate(COFFEE):
            s = 1 if i < 2 else -1
            _take(r, k, 0.022)
            _drive(r, False)
            dx, dy = _seat(s * (-0.102 if i % 2 == 0 else 0.102), s * 0.366, r.seed)
            _place(r, k, -DESK + dx, dy, 0.774)
            if i < 3:
                _drive(r, True)
    elif r.number == 25:
        _pick_orders(r)
    else:
        raise ValueError(r.number)


# Each carton has two compartments, one per article.
STOCK: dict[str, V] = {
    "bottle": (1.088, 0.235, 0.782),
    "blocker": (0.865, 0.235, 0.805),
    "case": (1.09, -0.235, 0.861),
    "vial": (0.865, -0.445, 0.781),
    "blue": (0.865, 0.465, 0.765),
}
DIMENSIONS: dict[str, V] = {
    "bottle": (0.058, 0.05, 0.084),
    "blocker": (0.069, 0.05, 0.13),
    "case": (0.136, 0.05, 0.05),
    "vial": (0.048, 0.048, 0.082),
    "blue": (0.05, 0.05, 0.05),
}
COLORS = {"bottle": RED, "blocker": (0.5, 0.53, 0.57), "case": ORANGE, "vial": GREEN, "blue": BLUE}
PACK = {
    "bottle": (-1.133, 0.235),
    "blue": (-0.947, 0.235),
    "case": (-1.117, -0.235),
    "vial": (-0.935, -0.235),
}
BUFFER = (0.864, 0.0)
BASE_Z = 0.748
HALF_X = 0.18
HALF_Y = 0.139


def _orders(w: ET.Element, seed: int) -> list[str]:
    _desk(w)
    for i, y in enumerate((0.235, -0.235)):
        bottom = 0.74 + i * 0.096
        if i:
            _box(w, (1.133, y, 0.788), (0.31, 0.294, 0.096), STEEL)
        for side in (-1, 1):
            _box(w, (1.167, y + side * 0.146, bottom + 0.234), (0.242, 0.008, 0.468), STEEL)
        _box(w, (1.133, y, bottom + 0.478), (0.327, 0.30, 0.02), WOOD)
        _box(w, (1.29, y, bottom + 0.234), (0.008, 0.292, 0.468), STEEL)
        # Card on shelf and matching carton. A red stripe and first letter A
        # indicate priority. Two colour swatches identify the articles.
        for x in (0.961, -0.846):
            side = 1 if x > 0 else -1
            z = bottom + 0.480 if x > 0 else 0.798
            _box(w, (x, y, z), (0.009, 0.282, 0.108), WHITE, **DECOR)
            _line(w, "A" if i == 0 else "B", x - side * 0.005, side, y + side * 0.101, z, 0.07)
            if i == 0:
                _box(w, (x - side * 0.006, y, z + 0.046), (0.002, 0.271, 0.012), RED, **DECOR)
            for j, k in enumerate((("bottle", "blue"), ("case", "vial"))[i]):
                _box(
                    w,
                    (x - side * 0.006, y + side * (0.018 - 0.088 * j), z),
                    (0.002, 0.062, 0.060),
                    COLORS[k],
                    **DECOR,
                )
                if k == "vial":
                    _box(
                        w,
                        (x - side * 0.008, y - side * 0.07, z),
                        (0.002, 0.005, 0.044),
                        WHITE,
                        **DECOR,
                    )
                    for sign in (-1, 1):
                        _box(
                            w,
                            (x - side * 0.008, y - side * 0.07 + sign * 0.006, z + 0.016),
                            (0.002, 0.006, 0.020),
                            WHITE,
                            quat=f".92388 {sign * 0.38268} 0 0",
                            **DECOR,
                        )
        _box(w, (-DESK, y, 0.744), (0.376, 0.294, 0.008), WOOD, name=f"carton_base{i}")
        for side in (-1, 1):
            _box(w, (-DESK + side * (HALF_X + 0.004), y, 0.796), (0.008, 0.294, 0.096), WOOD)
            _box(w, (-DESK, y + side * (HALF_Y + 0.004), 0.796), (0.36, 0.008, 0.096), WOOD)
        _box(w, (-DESK + (0.001 if not i else 0.025), y, 0.78), (0.006, 0.278, 0.064), TRIM)
    _box(w, (*BUFFER, 0.7401), (0.104, 0.116, 0.0002), TRIM, **DECOR)
    keys = [key for key in STOCK if key != "blue" or seed == 42]
    for key in keys:
        b = _body(w, key, STOCK[key])
        x, y, z = DIMENSIONS[key]
        if key in ("bottle", "vial"):
            _box(b, (0.0, 0.0, -0.006), (x, y, z - 0.012), COLORS[key], mass=".065")
            _disk(b, (0.0, 0.0, z / 2 - 0.006), 0.015, 0.012, WHITE, mass=0.003)
        else:
            _box(b, ZERO, (x, y, z), COLORS[key], mass=".069")
    return keys


def _pick_orders(r: Rig) -> None:
    r.robot.move_forward(DRIVE)
    _take(r, "blocker", 0.047)
    _place(r, "blocker", *BUFFER, STOCK["blocker"][2])
    keys = [k for k in PACK if k in r.initial]
    for i, k in enumerate(keys):
        if k in ("bottle", "case"):
            x, y, z = r.snapshot()["objects"][k]
            h = z + (0.025 if k == "bottle" else 0.0)
            r.move(0.822, y, 1.0)
            r.move(0.822, y, h + 0.046)
            r.move(x, y, h + 0.046)
            r.move(x, y, h)
            r.robot.close_gripper()
            r.move(x, y, h + 0.046)
            r.move(0.822, y, h + 0.046)
            r.move(0.822, y, 1.0)
            assert r.snapshot()["bilateral"] == [k], (k, r.snapshot())
        else:
            _take(r, k, 0.024 if k == "vial" else 0.0)
        _drive(r, False)
        _place(r, k, *PACK[k], BASE_Z + DIMENSIONS[k][2] / 2)
        _drive(r, True)
        if i == 0:
            _take(r, "blocker", 0.047)
            _place(r, "blocker", *STOCK["blocker"])
    r.extra["missing"] = {"bleu": 1} if "blue" not in r.initial else {}


def _actual_inside(r: Rig, key: str, b: int) -> bool:
    """Conservative rotated box bounds include the neck and cap."""
    x, y, z = r.d.xpos[b]
    width, height, depth = DIMENSIONS[key]
    dx, dy, dz = np.abs(r.d.xmat[b].reshape(3, 3)) @ np.array((width, height, depth)) / 2.0
    cx, cy = PACK[key]
    return bool(
        abs(x + DESK) + dx <= HALF_X
        and abs(y - cy) + dy <= HALF_Y
        and BASE_Z - 0.002 <= z - dz <= BASE_Z + 0.002
        and z + dz <= BASE_Z + 0.096
        and abs(x - cx) < 0.053
        and r.d.xmat[b, 8] > 0.98
        and (key != "case" or abs(r.d.xmat[b, 0]) > 0.985)
    )


def _initialize(r: Rig) -> None:
    e = r.extra
    if "ids" not in e:
        e.update(
            ids={k: b for b, k in r.items.items()},
            held=set(),
            doubles=0,
            on_floor=False,
            travel=dict.fromkeys(r.initial, 0.0),
            previous=r.d.xpos[r.base, :2].copy(),
            neighbor_shift=0.0,
            stem_hits=0,
            stems={i for i in range(r.m.ngeom) if r.m.geom(i).name.startswith("stem_")},
            tilted=False,
            loaded=False,
            staged=False,
            packed_at={},
            taken=set(),
            cycle=set(),
            repeats=0,
            stem_pairs=set(),
            retrieved=set(),
            early_pivot=False,
            inside_since={},
        )


def after_step(r: Rig) -> None:
    if r.warming:
        return
    _initialize(r)
    e = r.extra
    d = r.d
    now = {name for name, sides in r.contacts.items() if len(sides) == 2}
    # A transient loss of a pad contact is not a second commanded pick.
    if d.ctrl[r.arm.grip] < 1.0:
        e["cycle"].clear()
    for key in now - e["cycle"]:
        e["cycle"].add(key)
        e["repeats"] += int(key in e["taken"])
        e["taken"].add(key)
    if len(now) > 1 and len(e["held"]) < 2:
        e["doubles"] += 1
    e["held"] = now
    if r.number == 20:
        for name in NEIGHBORS:
            b = e["ids"][name]
            e["neighbor_shift"] = max(e["neighbor_shift"], math.dist(d.xpos[b], r.initial[name]))
        pairs = set()
        for c in d.contact:
            a, b = map(int, c.geom)
            if a in e["stems"] or b in e["stems"]:
                pairs.add((a, b))
        e["stem_hits"] += len(pairs - e["stem_pairs"])
        e["stem_pairs"] = pairs
    if r.number in (22, 25):
        pos = d.xpos[r.base, :2]
        for key in now:
            e["travel"][key] += math.dist(pos, e["previous"])
        e["previous"][:] = pos
    if r.number == 25:
        for c in d.contact:
            a, b = (r.bodies[i] for i in c.geom)
            if a in r.items and b in r.items:
                for top, bottom in ((a, b), (b, a)):
                    if (
                        r.items[bottom] in ("bottle", "vial")
                        and d.xpos[top, 2] > d.xpos[bottom, 2] + 0.025
                    ):
                        e["loaded"] = True
        blocker = d.xpos[e["ids"]["blocker"]]
        if (
            math.dist(blocker, (*BUFFER, STOCK["blocker"][2])) < 0.021
            and "blocker" not in r.contacts
        ):
            e["staged"] = True
        case = e["ids"]["case"]
        if d.xpos[case, 0] > 0.944 and d.xmat[case, 0] < 0.99:
            e["early_pivot"] = True
        for key in ("case", "bottle"):
            b = e["ids"][key]
            if key in now and d.xpos[b, 0] < 0.95 and d.xpos[b, 2] > STOCK[key][2] + 0.02:
                if key == "case" or e["staged"]:
                    e["retrieved"].add(key)
        if d.xmat[e["ids"]["vial"], 8] < 0.9:
            e["tilted"] = True
        if r.frames % 10 == 0:
            for i, group in enumerate((("bottle", "blue"), ("case", "vial"))):
                complete = all(
                    k not in r.contacts
                    and _actual_inside(r, k, e["ids"][k])
                    and np.linalg.norm(d.cvel[e["ids"][k], 3:]) < 0.02
                    for k in group
                    if k in r.initial
                )
                if complete:
                    start = e["inside_since"].setdefault(i, r.elapsed)
                    if r.elapsed - start >= 0.5:
                        e["packed_at"].setdefault(i, r.elapsed)
                else:
                    e["inside_since"].pop(i, None)
                    e["packed_at"].pop(i, None)
    if min(d.xpos[b, 2] for b in r.items) < 0.30:
        e["on_floor"] = True


def _pattern(points: list[V]) -> tuple[float, float]:
    """Rows are unordered, only their spacing and signed offset matter."""
    rows = sorted(points)
    a, b = sorted(rows[:2], key=lambda p: p[1])
    c, d = sorted(rows[2:], key=lambda p: p[1])
    spacing = max(
        abs(b[1] - a[1] - PITCH),
        abs(d[1] - c[1] - PITCH),
        abs(a[0] - b[0]),
        abs(c[0] - d[0]),
        abs((d[0] + c[0] - b[0] - a[0]) / 2 - PITCH),
    )
    return spacing, max(abs(a[1] - c[1] - PITCH / 2), abs(b[1] - d[1] - PITCH / 2))


def _judge_plants(r: Rig) -> dict[str, Any]:
    e = r.extra
    points = r.snapshot()["objects"]
    pitch, offset = _pattern([points[k] for k in CROP])
    vertical = all(
        r.d.xmat[b, 8] > 0.98
        and abs(r.d.xpos[b, 2] - 0.765) < 0.003
        and 0.49 < r.d.xpos[b, 0] < 1.09
        and abs(r.d.xpos[b, 1]) < 0.55
        for b in r.items
    )
    return dict(
        success=vertical
        and max(pitch, offset) <= 0.012
        and e["neighbor_shift"] <= 0.005
        and not e["stem_hits"]
        and all(r.lifts[k] > 0.025 for k in CROP),
        pitch_error_m=pitch,
        offset_error_m=offset,
        protected_shift_m=e["neighbor_shift"],
        stem_contacts=e["stem_hits"],
        upright=vertical,
    )


def _judge_axles(r: Rig) -> dict[str, Any]:
    rails: dict[str, set[str]] = {k: set() for k in r.initial}
    for contact in r.d.contact:
        a, b = map(int, contact.geom)
        for g, h in ((a, b), (b, a)):
            item = r.items.get(r.bodies[g])
            label = r.m.geom(h).name
            if item and label.startswith("vee_"):
                rails[item].add(label)
    matched = 0
    for i, keys in enumerate((("long",), ("short", "spare"))):
        for key in keys:
            b = r.extra["ids"][key]
            # Test the shoulder direction, never impose a rotation around the shaft.
            x, y, z = r.d.xpos[b]
            if (
                r.d.xmat[b, 0] > 0.993
                and abs(x - 0.868) < 0.009
                and abs(y - (0.155 if i == 0 else -0.155)) < 0.01
                and r.lifts[key] > 0.025
                and all(
                    f"vee_{i}_{end}_{side}" in rails[key] for end in (-1, 1) for side in (-1, 1)
                )
            ):
                matched += 1
    tray = sum(
        0.448 < x < 0.672 and abs(y) < 0.204 and 0.74 < z < 0.82
        for x, y, z in r.snapshot()["objects"].values()
    )
    return dict(
        success=matched == 2 and tray == 1,
        loaded=matched,
        returned_to_tray=tray,
        double_grasps=r.extra["doubles"],
        regrasps=r.extra["repeats"],
        journal_contacts={k: len(v) for k, v in rails.items()},
    )


def _seat(x: float, y: float, seed: int) -> tuple[float, float]:
    a = math.radians(15 if seed == 43 else 0)
    return (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a))


def _judge_coffee(r: Rig) -> dict[str, Any]:
    count = 0
    e = r.extra
    for side in (1, -1):
        right = _seat(-side, 0.0, r.seed)
        outward = _seat(0.0, side, r.seed)
        entries: dict[str, float] = {}
        for b, key in r.items.items():
            x, y, z = r.d.xpos[b]
            lateral = (x + DESK) * right[0] + y * right[1]
            depth = (x + DESK) * outward[0] + y * outward[1]
            if not (
                0.27 <= depth <= 0.46
                and abs(lateral) <= 0.196
                and abs(z - 0.774) < 0.003
                and r.d.xmat[b, 8] > 0.98
            ):
                continue
            if (
                key.startswith("cup")
                and r.d.xmat[b, 0] * right[0] + r.d.xmat[b, 3] * right[1] < 0.93
            ):
                continue
            entries[key[:3]] = lateral
        if "cup" in entries and "jar" in entries and 0.104 < entries["cup"] - entries["jar"] < 0.30:
            count += 1
    return dict(
        success=count == 2 and all(r.lifts[k] > 0.04 and e["travel"][k] > 0.30 for k in COFFEE),
        correct_places=count,
        loaded_distance_m=sum(e["travel"].values()),
    )


def _judge_orders(r: Rig) -> dict[str, Any]:
    e = r.extra
    keys = [key for key in PACK if key in r.initial]
    inside = sum(_actual_inside(r, key, e["ids"][key]) for key in keys)
    returned = math.dist(r.d.xpos[e["ids"]["blocker"]], STOCK["blocker"]) < 0.015
    priority = all(i in e["packed_at"] for i in (0, 1)) and e["packed_at"][0] < e["packed_at"][1]
    declared = e.get("missing")
    stock_ok = declared == ({} if "blue" in keys else {"bleu": 1}) and all(
        type(v) is int for v in declared.values()
    )
    carried = all(e["travel"][k] > 0.30 and r.lifts[k] > 0.035 for k in keys)
    return dict(
        success=inside == len(keys)
        and returned
        and priority
        and stock_ok
        and carried
        and len(e["retrieved"]) == 2
        and not e["loaded"]
        and not e["tilted"]
        and not e["early_pivot"],
        packed=inside,
        available=len(keys),
        blocker_returned=returned,
        priority_first=priority,
        stock_report_correct=stock_ok,
        fragile_loaded=e["loaded"],
        vial_tilted=e["tilted"],
        compound_picks=len(e["retrieved"]),
        loaded_distance_m=sum(e["travel"].values()),
        early_pivot=e["early_pivot"],
        completion_s={str(i): t for i, t in e["packed_at"].items()},
    )


def verdict(r: Rig) -> dict[str, Any]:
    # An agent can finish immediately, before the first post-warmup physics frame.
    _initialize(r)
    result = {20: _judge_plants, 21: _judge_axles, 22: _judge_coffee, 25: _judge_orders}[r.number](
        r
    )
    end = r.snapshot()
    # Samples at 10 Hz. Contact and drift are evaluated through the whole final window.
    window = [a for a in r.samples if a["time"] >= end["time"] - 2.1]
    drift = max(math.dist(a["objects"][k], end["objects"][k]) for a in window for k in r.initial)
    stable = (
        len(window) >= 20
        and drift < 0.005
        and all(not a["contacts"] for a in window)
        and all(math.dist(r.d.site_xpos[r.arm.site], p) > 0.075 for p in end["objects"].values())
    )
    result.update(drift_m=drift, stable=stable, fallen=r.extra["on_floor"])
    result["success"] = bool(result["success"] and stable and not r.extra["on_floor"])
    return result
