"""Privileged feasibility test, separate from the public tools."""

from collections import Counter
from math import atan2, cos, pi, remainder, sin

from .runtime import Rig
from .scene import BATCH, BINS, KEYS, PATCHES

NAMES = {
    "jug": "bidon",
    "cap": "capsule",
    "carrier": "porte-bouteilles",
    "tube": "étui long",
    "waist": "flacon large",
    "bottle": "bouteille",
    "carton": "carton",
    "pot": "pot",
    "can": "canette",
    "flask": "flacon",
    "flat": "carton aplati",
    "lid": "couvercle",
    "sleeve": "étui en carton fin",
    "crushed": "canette écrasée",
}


def pick_pose(r: Rig, j: int) -> tuple[float, float, float, float]:
    b = r.d.body(KEYS[j])
    p = BATCH[j]
    m = b.xmat.reshape(3, 3)
    x, y, z = map(float, b.xpos)
    if abs(m[2, 2]) < 0.2 and p.kind in ("can", "bottle", "pot", "flask"):
        # The free body's origin is the centre of its bottom face.
        length = p.height - (0.021 if p.kind in ("bottle", "flask") else 0)
        x, y, z = map(float, b.xpos + m[:, 2] * length / 2)
        return x, y, z + 0.004, remainder(atan2(m[1, 2], m[0, 2]), pi)
    if p.kind in ("jug", "waist"):
        offset = 0.021 if p.kind == "jug" else -0.009
        x, y, z = map(float, b.xpos + offset * m[:, 0])
    if p.kind == "cap" or j == 21:
        carrier = r.d.body(KEYS[20]).xmat.reshape(3, 3)
        return x, y, z + p.grip, remainder(atan2(carrier[1, 0], carrier[0, 0]) + pi / 2, pi)
    yaw = 0.0 if p.kind in ("pot", "lid") else remainder(atan2(m[1, 0], m[0, 0]), pi)
    return x, y, z + p.grip, yaw


def approach(r: Rig, x: float, y: float, z: float, yaw: float) -> None:
    u, v, a = r.snapshot()["robot"]
    c, s = cos(a), sin(a)
    q = (yaw - a) / 2
    r.robot.move_arm(
        (x - u) * c + (y - v) * s,
        (y - v) * c - (x - u) * s,
        z,
        [0.0, -sin(q), cos(q), 0.0],
        "robot",
    )


DETAIL = {
    18: "Goulot décentré",
    19: "Capsule dans le carton",
    21: "Extraire le pot",
    20: "Serrer la cloison",
    22: "Prise près du bord",
    25: "Dégager les deux pots",
    26: "Viser la taille du flacon",
}
ROUTE = (18, 22, 19, 21, 20, 25, 23, 24, 26, 3, 0, 1, 4, 5, 9, 7, 8, 11, 16, 12, 14, 13, 17)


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
            DETAIL[j]
            if j in DETAIL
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
        approach(r, x, y, 1.04, yaw)
        if images:
            robot.observe("wrist")
        approach(r, x, y, z, yaw)
        robot.close_gripper()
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
        release = 0.91 if p.kind == "jug" else 0.875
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
