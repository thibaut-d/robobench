"""Free, unsnapped tetrominoes. Operator construction and geometry-only acceptance."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any
from xml.etree import ElementTree as ET

import numpy as np

from robobench.mj.scenes import DECOR, _box, _xyz

from .tiles import COLORS, PARTS, PITCH, cells

if TYPE_CHECKING:
    from .runtime import Rig

ORDER = PARTS[0]
CENTER = 0.70
BASE = 0.28
SOURCES = [
    (0.66, -0.20),
    (0.62, 0.24),
    (0.875, -0.205),
    (-1.36, -0.24),
    (0.58, -0.43),
    (0.775, 0.46),
    (0.598, -0.674),
    (0.768, -0.46),
    (-1.087, -0.53),
]


def grid(i: int) -> np.ndarray:
    return np.array(cells(0, i + 1), dtype=float)


def dest(i: int) -> np.ndarray:
    x, z = grid(i).mean(axis=0)
    return np.array([CENTER + (x - 2.5) * PITCH, 0.0, BASE + (z + 0.5) * PITCH])


def furnish(root: ET.Element, number: int, seed: int) -> list[str]:
    w = root.find("worldbody")
    assert w is not None
    _box(w, (CENTER, 0.0, BASE / 2), (0.326, 0.106, BASE), (0.19, 0.28, 0.32), name="plinth")
    for column in range(6):
        _box(
            w,
            (CENTER + (column - 2.5) * PITCH, 0.0, BASE + 0.0001),
            (0.047, 0.046, 0.0002),
            (0.95, 0.83, 0.47),
            **DECOR,
        )
    for i, k in enumerate(ORDER):
        x, y = SOURCES[i]
        if seed == 43:
            # A full reflection puts the wrist through the partially built wall
            # on approach to L. Exchange the leading pair and stagger the rear picks.
            if k in "IO":
                y = -y
            elif x < 0:
                y += 0.06 if k == "o" else -0.035
        shape = grid(i)
        offsets = (shape - shape.mean(axis=0)) * PITCH
        z = 0.025 - offsets[:, 1].min()
        body = ET.SubElement(
            w, "body", name=k, pos=_xyz((x, y, z)), quat="0 0 0 1" if x < 0 else "1 0 0 0"
        )
        ET.SubElement(body, "freejoint")
        for j, (u, v) in enumerate(offsets):
            ET.SubElement(
                body,
                "geom",
                name=f"tile_{k}_{j}",
                type="box",
                mass=".025",
                pos=_xyz((u, 0.0, v)),
                size=".0235 .022 .02475",
                rgba=COLORS[k] + " 1",
                solref=".006 1",
                friction=".9 .004 .0001",
                condim="4",
            )
        if k in "ZS":
            _box(
                w,
                (x - (0.05 if k == "S" else 0.026), y, 0.02495),
                (0.033, 0.039, 0.0499),
                (0.25, 0.32, 0.38),
                name=f"rest_{k}",
            )
    return list(ORDER)


def place(r: Rig, i: int) -> None:
    k = ORDER[i]
    p = r.d.body(k).xpos.copy()
    shape = grid(i)
    x, z = shape.mean(axis=0)
    top = shape[shape[:, 1] == shape[:, 1].max(), 0]
    gripx = float(np.clip(x, top.min() - 0.16, top.max() + 0.16))
    offset = np.array([(gripx - x) * PITCH, 0.0, (shape[:, 1].max() - z) * PITCH + 0.004])
    rear = p[0] < 0
    if rear:
        r.robot.move_arm_to_pose("stow")
        r.face(math.pi)
        r.robot.move_forward(0.52)
    origin = p + offset * ([-1.0, -1.0, 1.0] if rear else [1.0, 1.0, 1.0])
    target = dest(i) + offset

    def move(goal: np.ndarray) -> None:
        r.move(*[float(v) for v in goal])

    move(np.array([*origin[:2], 0.91]))
    move(origin)
    r.robot.close_gripper()
    move(np.array([*origin[:2], 0.87]))
    if r.snapshot()["bilateral"] != [k]:
        raise RuntimeError(f"Prise perdue {k}")
    if rear:
        r.robot.move_arm_to_pose("stow")
        r.robot.move_backward(0.52)
        r.face(0.0)
    move(np.array([*target[:2], 0.87]))
    move(target + np.array([0.0, 0.0, 0.042]))
    err = r.d.body(k).xpos - dest(i)
    tip = r.d.site_xpos[r.arm.site].copy()
    move(tip - err + [0.0, 0.0, 0.002])
    r.robot.open_gripper()
    move(np.array([*target[:2], 0.88]))


def reference(r: Rig) -> None:
    for i in range(len(ORDER)):
        place(r, i)
    r.robot.move_arm_to_pose("stow")


def alignment(centers: np.ndarray, axes: np.ndarray) -> tuple[bool, float, int]:
    """Accept any tiling, independent of piece identity, colour and placement order."""
    grid_origin = np.array([CENTER - 2.5 * PITCH, 0.0, BASE + 0.5 * PITCH])
    coords = (centers - grid_origin) / PITCH
    indices = np.rint(coords)
    indices[:, 1] = 0
    error = float(np.max(np.linalg.norm(coords - indices, axis=1)) * PITCH)
    occupied = len({(x, z) for x, _, z in indices if 0 <= x < 6 and 0 <= z < 6})
    upright = np.all(np.abs(axes[:, 1, 1]) >= 0.998) and np.all(
        np.abs(axes[:, 0, :]).max(axis=1) >= 0.998
    )
    return bool(occupied == 36 and error < 0.006 and upright), error, occupied


def supported(r: Rig) -> bool:
    """Every component must be supported by the plinth, with no outside contact."""
    plinth = r.m.geom("plinth").id
    edges = []
    for a, b in r.d.contact.geom:
        x, y = r.bodies[a], r.bodies[b]
        if x not in r.items:
            if y not in r.items:
                continue
            x, y, b = y, x, a
        if y not in r.items and b != plinth:
            return False
        edges.append((x, y))
    reached = {0}
    for _ in ORDER:
        for x, y in edges:
            if x in reached or y in reached:
                reached.update((x, y))
    return reached.issuperset(r.items)


def inspect_wall(r: Rig) -> tuple[bool, float, int]:
    ids = r.extra.get("cells")
    if ids is None:
        ids = [r.m.geom(f"tile_{k}_{j}").id for k in ORDER for j in range(4)]
        r.extra["cells"] = ids
    valid, error, occupied = alignment(
        r.d.geom_xpos[ids], r.d.xmat[list(r.items)].reshape(-1, 3, 3)
    )
    return valid and supported(r), error, occupied


def after_step(r: Rig) -> None:
    if r.warming or r.frames % 10 or r.extra.get("last") == r.frames:
        return
    e = r.extra
    e["last"] = r.frames
    now = r.elapsed
    ready = e.setdefault("ready", {})
    armed = e.setdefault("armed", {})
    episodes = e.setdefault("episodes", [])
    held = {k for k, v in r.contacts.items() if len(v) == 2}
    for k in held - e.get("held", set()):
        picks = e.setdefault("picks", {})
        picks[k] = picks.get(k, 0) + 1
    e["held"] = held
    quiet = True
    for b, k in r.items.items():
        x, y, z = r.d.xpos[b]
        lean = abs(r.d.xmat[b, 4]) < 0.9
        if k in held:
            armed.pop(k, None)
        elif k in armed and (armed[k] - z >= PITCH or lean):
            if not e.get("ongoing"):
                episodes.append({"start": now, "pieces": []})
                e["ongoing"] = True
            episodes[-1]["pieces"].append(k)
            del armed[k]
            e["quiet"] = now
        resting = np.linalg.norm(r.d.qvel[r.m.body_dofadr[b] : r.m.body_dofadr[b] + 6]) < 0.035
        quiet = quiet and bool(resting or k in held)
        if (
            resting
            and k not in r.contacts
            and not lean
            and abs(x - CENTER) < 0.17
            and abs(y) < 0.04
            and z >= BASE
        ):
            if now - ready.setdefault(k, now) >= 0.3:
                armed[k] = float(z)
        else:
            ready.pop(k, None)
    if not quiet:
        e["quiet"] = now
    if now - e.get("quiet", now) >= 1.0:
        e["ongoing"] = False
    if len(r.grasped) < 9:
        return
    ok, error, _ = inspect_wall(r)
    if ok:
        e.setdefault("stable", now)
        e["peak_error"] = max(e.get("peak_error", 0.0), error)
    else:
        e.pop("stable", None)
        e["peak_error"] = 0.0


def verdict(r: Rig) -> dict[str, Any]:
    valid, error, occupied = inspect_wall(r)
    e = r.extra
    seconds = r.elapsed - e.get("stable", r.elapsed)
    return dict(
        success=valid and seconds >= 5 and min(r.lifts.values()) > 0.025,
        cells=occupied,
        stable_seconds=seconds,
        max_error_mm=1000 * error,
        stable_peak_mm=e.get("peak_error", 0.0) * 1000,
        collapses=len(e.get("episodes", [])),
        episodes=e.get("episodes", []),
        regrips=sum(max(0, n - 1) for n in e.get("picks", {}).values()),
    )
