"""Plant compact soil blocks in four open pockets along staggered lettuce rows."""

import math
from typing import TYPE_CHECKING
from xml.etree import ElementTree as ET

from robobench.api import Data
from robobench.mj.model import node
from robobench.mj.scenes import DECOR, _box
from robobench.v3.field import BED, leaves
from robobench.v3.operations import ZERO, _body, _disk, _place, _take

if TYPE_CHECKING:
    from .runtime import Rig

NAMES = ("plant1", "plant2", "plant3", "plant4")
SOIL = (0.246, 0.135, 0.057)
CRATE = (0.145, 0.305, 0.237)
H = 0.016
D = 0.025


def slots(seed: int) -> list[tuple[float, float]]:
    shift = 0.11 if seed == 42 else 0.09
    return [
        (x, y + shift) for x, ys in [(1.017, (0.043, -0.217)), (0.769, (0.173, -0.087))] for y in ys
    ]


def furnish(root: ET.Element, number: int, seed: int) -> list[str]:
    w = node(root, "worldbody")
    chassis = node(w, "body[@name='chassis']")
    # Cantilevered nursery tray. Its support is part of the wheeled base.
    for y in (-0.206, -0.172):
        _box(chassis, (0.46, y, 0.44), (0.176, 0.028, 0.036), (0.24, 0.27, 0.25), mass=".21")
    for x in (0.524, 0.681):
        _box(chassis, (x, -0.39, 0.454), (0.024, 0.40, 0.032), (0.24, 0.27, 0.25), mass=".14")
    _box(chassis, (0.60, -0.221, 0.45), (0.19, 0.02, 0.025), (0.24, 0.27, 0.25), mass=".08")
    _box(chassis, (0.601, -0.441, 0.48), (0.305, 0.362, 0.02), CRATE, name="tray", mass=".41")
    for s in (-1, 1):
        _box(
            chassis,
            (0.601 + s * 0.149, -0.441, 0.503),
            (0.007, 0.362, 0.027),
            CRATE,
            name=f"railx{s}",
            mass=".08",
        )
        _box(
            chassis,
            (0.601, -0.441 + s * 0.177, 0.503),
            (0.30, 0.007, 0.027),
            CRATE,
            name=f"raily{s}",
            mass=".08",
        )
    for i, k in enumerate(NAMES):
        x = 0.675 if i < 2 else 0.527
        y = -0.521 if i % 2 else -0.361
        b = _body(w, k, (x, y, 0.491 + D))
        _box(b, ZERO, (0.053, 0.05, 0.05), SOIL, mass=".057", name=k + "_soil")
        _disk(
            b, (0.019, 0, 0.043), 0.003, 0.036, (0.42, 0.65, 0.16), mass=0.00065, name="stem_" + k
        )
        leaves(b, (0.019, 0, 0.055), 0.044, 0.65 * i, 8)
        leaves(b, (0.019, 0, 0.06), 0.028, 0.45 * i, 5)
    # Build the upper soil layer from strips surrounding each real socket.
    points = slots(seed)
    for row, x in enumerate((1.017, 0.769)):
        start = -0.57
        for y in sorted(y for u, y in points if u == x):
            length = y - 0.04 - start
            _box(
                w,
                (x, start + length / 2, BED + H / 2),
                (0.248, length, H),
                (1.0, 1.0, 1.0),
                material="loam",
            )
            for s in (-1, 1):
                _box(
                    w,
                    (x + s * 0.082, y, BED + H / 2),
                    (0.084, 0.08, H),
                    (1.0, 1.0, 1.0),
                    material="loam",
                )
            start = y + 0.04
            _box(w, (x, y, BED + 0.0002), (0.08, 0.08, 0.0004), (0.16, 0.085, 0.037), **DECOR)
        _box(
            w,
            (x, (start + 0.57) / 2, BED + H / 2),
            (0.248, 0.57 - start, H),
            (1.0, 1.0, 1.0),
            material="loam",
        )
        for idx, y in enumerate((points[row * 2][1] + 0.26, points[row * 2 + 1][1] - 0.26)):
            _disk(
                w,
                (x, y, BED + 0.043),
                0.032,
                0.053,
                (0.156, 0.39, 0.118),
                mass=0.03,
                name=f"neighbour{row}{idx}",
            )
            leaves(w, (x, y, BED + 0.046), 0.094, y * 6, 10)
    return list(NAMES)


def allow_contact(r: "Rig", a: int, b: int) -> bool:
    return bool(
        (r.m.geom(a).name or "").startswith(("tray", "railx", "raily")) and r.bodies[b] in r.items
    )


def after_step(r: "Rig") -> None:
    if r.warming:
        return
    e = r.extra
    if "stems" not in e:
        e.update(stems={r.m.geom("stem_" + name).id for name in NAMES}, damaged=set(), stable=0.0)
    for a, b in r.d.contact.geom:
        if (a in e["stems"] and r.bodies[b] in r.robot_ids) or (
            b in e["stems"] and r.bodies[a] in r.robot_ids
        ):
            e["damaged"].add(r.m.geom(int(a if a in e["stems"] else b)).name)
    if r.frames % 10 == 0:
        if (
            not r.contacts
            and all(abs(r.d.xpos[i, 2] - (BED + D)) < 0.004 for i in r.items)
            and max(abs(r.d.qvel)) < 0.04
        ):
            e["stable"] += 0.02
        else:
            e["stable"] = 0.0


def reference(r: "Rig") -> None:
    for i, (k, (x, y)) in enumerate(zip(NAMES, slots(r.seed), strict=True)):
        r.extra["caption"] = f"Prise de la motte {i + 1} dans la cagette"
        _take(r, k, 0.006)
        r.extra["caption"] = f"Repiquage · rang {'éloigné' if i < 2 else 'proche'}"
        _place(r, k, x, y, BED + D)
    r.extra["caption"] = "Retrait du bras"
    r.robot.move_arm_to_pose("stow")


def verdict(r: "Rig") -> Data:
    count = 0
    err = []
    for x, y in slots(r.seed):
        i = min(r.items, key=lambda j: math.dist(r.d.xpos[j, :2], (x, y)))
        dx = math.dist(r.d.xpos[i, :2], (x, y))
        err.append(round(dx * 1000, 2))
        if (
            dx < 0.013
            and abs(r.d.xpos[i, 2] - BED - D) < 0.003
            and r.d.xmat[i, 8] > 0.98
            and r.lifts[r.items[i]] > 0.035
        ):
            count += 1
    damaged = len(r.extra.get("damaged", ()))
    stable = r.extra.get("stable", 0.0) >= 1
    return dict(
        success=count == 4 and not damaged and stable,
        planted=count,
        damaged_stems=damaged,
        stable=stable,
        error_mm=err,
    )
