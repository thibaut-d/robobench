"""Privileged feasibility test, separate from the public tools."""

from collections import Counter
from math import asin, atan2, cos, pi, remainder, sin

from robobench.softbench.reference import PROBE, holding_force
from robobench.sorting.reference import DETAIL, approach
from robobench.sorting.reference import NAMES as LABELS
from robobench.sorting.reference import ROUTE as BASE_ROUTE
from robobench.sorting.reference import pick_pose as rigid_pose
from robobench.sorting.scene import BINS, PATCHES

from .runtime import Rig
from .scene import BATCH, KEYS, SOFT, SUPPORTS

NAMES = {**LABELS, "foam": "calage souple"}
# The last sleeve must be picked before its support.
ROUTE = (*BASE_ROUTE[:5], 30, *BASE_ROUTE[5:17], 31, 11, 12, 14, 13, 17, 16, 32)
SLOPES = {22: "Appui sur un jouet", 25: "Appui sur un pot", 17: "Appui sur une canette écrasée"}


def pick_pose(r: Rig, j: int) -> tuple[float, float, float, float]:
    if j in SUPPORTS:
        b = r.d.body(KEYS[j])
        m = b.xmat.reshape(3, 3)
        x, y, z = b.xpos + m[:, 2] * BATCH[j].grip
        return float(x), float(y), float(z), remainder(atan2(m[1, 0], m[0, 0]), pi)
    if j == 24:
        # The neighbouring coupling leaves no room along the belt.
        x, y, z, _ = rigid_pose(r, j)
        return x, y, z, pi / 2
    if KEYS[j] not in SOFT:
        return rigid_pose(r, j)
    v = r.vertices[SOFT.index(KEYS[j])]
    x, y, z = v.mean(axis=(0, 1, 2))
    axis = (v[-1] - v[0]).mean(axis=(0, 1))
    return float(x), float(y), float(z + 0.006), remainder(atan2(axis[1], axis[0]), pi)


def tilt(r: Rig, j: int, yaw: float) -> float:
    m = r.d.body(KEYS[j]).xmat.reshape(3, 3)
    return asin(m[2, 0]) * (1 if m[0, 0] * cos(yaw) + m[1, 0] * sin(yaw) > 0 else -1)


def align(r: Rig, x: float, y: float, z: float, yaw: float, pitch: float) -> None:
    """Track the package normal through descent and lift, including reversed headings."""
    if not pitch:
        approach(r, x, y, z, yaw)
        return
    u, v, a = r.snapshot()["robot"]
    c, s = cos(a), sin(a)
    p, q = (pi - pitch) / 2, (yaw - a) / 2
    r.robot.move_arm(
        (x - u) * c + (y - v) * s,
        (y - v) * c - (x - u) * s,
        z,
        [cos(q) * cos(p), -sin(q) * sin(p), cos(q) * sin(p), sin(q) * cos(p)],
        "robot",
    )


def reference(r: Rig, images: bool = True) -> None:
    robot = r.robot
    counts: Counter[str] = Counter()
    r.extra["caption"] = "Tri des emballages sur tapis"
    if images:
        robot.observe("mast")
    for j in ROUTE:
        k, p = KEYS[j], BATCH[j]
        y = pick_pose(r, j)[1]
        if y > 0.125:
            r.extra["caption"] = "Avance du tapis   ·   Contrôle des objets suivants"
            robot.set_belt_speed(0.16)
            robot.wait_belt(round((y - 0.015) / 0.16, 2))
            robot.set_belt_speed(0.0)
            robot.wait_belt(0.55)
        x, y, z, yaw = pick_pose(r, j)
        label = (NAMES[p.kind] + " " + p.code).strip()
        print(k, r.frames, x, y, z, r.collisions, flush=True)
        mode = (
            SLOPES[j]
            if j in SUPPORTS
            else DETAIL[j]
            if j in DETAIL
            else "Effort régulé"
            if k in SOFT
            else "Dégager le dessus"
            if PATCHES[j].on is not None
            else "Objet couché"
            if PATCHES[j].side
            else "Prise fine"
            if p.kind in ("sleeve", "flat", "crushed")
            else "Prise"
        )
        r.extra["caption"] = (
            f"Prise   ·   {label}   ·   {mode}" if mode != "Prise" else f"Prise   ·   {label}"
        )
        pitch = tilt(r, j, yaw) if j in SUPPORTS else 0.0
        align(r, x, y, 1.04, yaw, pitch)
        if images:
            robot.observe("wrist")
        align(r, x, y, z, yaw, pitch)
        if j in SUPPORTS and "bearings" in r.extra:
            r.extra["bearings"][k]["before_grip"] = r.supports(j)
        if k in SOFT:
            r.extra["caption"] = "Sonder le calage à 1,25 N par doigt"
            robot.close_gripper(PROBE)
            width = float(robot.get_gripper_width()["width_mm"])
            force = holding_force(width)
            r.extra["caption"] = f"Maintien du calage   ·   {force:.2f} N par doigt".replace(
                ".", ","
            )
            robot.close_gripper(force)
            print("foam", j, width, force, r.filtered, r.held_peak, flush=True)
        else:
            robot.close_gripper()
        align(r, x, y, 1.04, yaw, pitch)
        if pitch:
            approach(r, x, y, 1.04, yaw)
        if r.snapshot()["bilateral"] != [k]:
            raise RuntimeError(f"Prise perdue {k}")
        r.extra["caption"] = f"Dépose   ·   {label} vers le bac {p.stream}"
        _, v, _ = BINS[p.stream]
        offsets = (
            (-0.108, -0.036, 0.036, 0.108)
            if p.stream in ("FIBRE", "MÉTAL")
            else (-0.084, 0.0, 0.084)
        )
        by = v + offsets[counts[p.stream] % len(offsets)]
        if p.kind == "carrier":
            by = v
        if p.kind == "waist":
            by = v + 0.086
        if p.kind == "jug":
            by = v - 0.088
        bx = 0.554 if p.kind == "jug" else 0.543
        release = 0.91 if p.kind == "jug" else 0.81 if j in SUPPORTS else 0.875
        counts[p.stream] += 1
        r.move(bx, by, 1.04)
        r.move(bx, by, release)
        robot.open_gripper()
        r.move(bx, by, 1.04)
        if r.dest[k] != p.stream or r.collisions:
            raise RuntimeError(f"Dépose incorrecte ou collision {k} {r.dest[k]}")
    r.extra["caption"] = "Fin du lot   ·   Les derniers indésirables rejoignent le contrôle"
    robot.move_arm_to_pose("stow")
    robot.set_belt_speed(0.20)
    robot.wait_belt(9.0)
    if not r.complete:
        robot.wait_belt(8.0)
    if images:
        robot.observe("mast")
