"""Three loading cycles in a guarded turning cell with a powered chuck."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any
from xml.etree import ElementTree as ET

import numpy as np

from robobench.mj.scenes import DECOR, _box, _xyz
from robobench.v3.factory import CERAMIC, GRAPHITE, INK, SILVER, TEAL, YELLOW, _cabinet, _round
from robobench.v3.operations import _body, _disk

if TYPE_CHECKING:
    from .runtime import Rig

PROMPT = (
    "Produis trois axes courts à partir des ébauches du bac. Range tous les axes terminés "
    "dans le plateau de sortie, y compris celui déjà dans le tour. Le cycle est automatique "
    "après insertion dans le mandrin et retrait du bras. Attends la réouverture et le feu "
    "vert avant de décharger. Laisse les ébauches longues dans le bac."
)
GREEN = (0.15, 0.85, 0.39)
RED = (0.95, 0.15, 0.06)
METAL = (0.56, 0.63, 0.69)
Z = 0.890
X = 0.878
OUT = 0.565
SLOTS = (-0.195, -0.315, -0.435, -0.555)
SHORT = ("blank1", "blank2", "blank3")
LONG = tuple(f"long{i}" for i in range(5))
STOCK = ("ready", *SHORT)
LIGHTS = ("cnc_status", *("finish_" + k for k in SHORT))
EXTRAS = ("shield", "jaw0", "jaw1", "jaw2")
STROKE = 0.36
HALF = 0.08


def _vee(w: ET.Element, x: float, y: float, z: float) -> None:
    for s in (-1, 1):
        _box(
            w,
            (x, y + 0.0125 * s, z - 0.02742),
            (0.022, 0.021, 0.010),
            GRAPHITE,
            euler=f"{s * math.pi / 6} 0 0",
        )


def _tool(w: ET.Element, motors: ET.Element) -> None:
    _cabinet(w)
    _box(w, (1.094, 0, 1.005), (0.11, 1.16, 0.53), CERAMIC)
    _box(w, (1.034, 0, 1.002), (0.012, 0.35, 0.495), GRAPHITE)
    _box(w, (1.032, 0, 1.251), (0.14, 0.41, 0.035), INK)
    _box(w, (1.0, 0, 1.23), (0.041, 0.276, 0.007), (0.97, 0.95, 0.89), **DECOR)
    for s in (-1, 1):
        _box(w, (0.91, s * 0.186, 0.985), (0.27, 0.022, 0.49), CERAMIC)
        _box(w, (0.775, s * 0.186, 0.985), (0.008, 0.028, 0.49), TEAL)
    # A small headstock, faceplate and support for the overhanging journal.
    _round(w, (1.011, 0, Z), 0.128, 0.074, INK, "1 0 0")
    _round(w, (0.971, 0, Z), 0.112, 0.014, METAL, "1 0 0")
    _round(w, (0.963, 0, Z), 0.035, 0.002, GRAPHITE, "1 0 0")
    _box(w, (X - 0.06, 0, 0.795), (0.041, 0.104, 0.11), TEAL)
    _box(w, (X - 0.06, 0, 0.850), (0.026, 0.078, 0.012), GRAPHITE)
    _vee(w, X - 0.06, 0, Z - 0.003)
    for j in range(3):
        a = j * 2 * math.pi / 3
        y, z = -math.sin(a), math.cos(a)
        key = f"jaw{j}"
        gap = 0.015 if not j else 0.0015
        rad = 0.025 + 0.016 + gap
        jaw = ET.SubElement(
            w, "body", name=key, pos=_xyz((X + 0.061, rad * y, Z + rad * z)), gravcomp="1"
        )
        ET.SubElement(jaw, "joint", name=key, type="slide", axis=_xyz((0.0, -y, -z)), damping=".4")
        ET.SubElement(motors, "position", name=key, joint=key, kp="6200", kv="53")
        _box(
            jaw,
            (0, 0, 0),
            (0.032, 0.030, 0.032),
            INK,
            euler=f"{a} 0 0",
            mass=".12",
            solref=".005 1",
        )
        _box(
            jaw,
            (0.015, 0.026 * y, 0.026 * z),
            (0.012, 0.025, 0.048),
            GRAPHITE,
            euler=f"{a} 0 0",
            mass=".045",
        )
        _box(
            jaw,
            (-0.0165, 0.002 * y, 0.002 * z),
            (0.001, 0.023, 0.004),
            YELLOW,
            euler=f"{a} 0 0",
            **DECOR,
        )
    # Shield moves laterally, leaving the loading face entirely free when parked.
    door = ET.SubElement(w, "body", name="shield", pos=_xyz((0.721, -STROKE, 0.992)))
    ET.SubElement(door, "joint", name="door", type="slide", axis="0 1 0")
    ET.SubElement(motors, "position", name="shield", joint="door", kp="1900", kv="90")
    _box(door, (0.0, 0.0, 0.0), (0.014, 0.352, 0.456), TEAL, material="glazing", mass=".5").set(
        "rgba", ".17 .43 .53 .32"
    )
    for s in (-1, 1):
        _box(door, (0, s * 0.175, 0), (0.025, 0.016, 0.468), TEAL, mass=".08")
        _box(door, (0, 0, s * 0.223), (0.022, 0.346, 0.027), TEAL, mass=".08")
    _box(door, (-0.02, 0.148, 0), (0.027, 0.016, 0.119), INK, mass=".07")
    _box(w, (0.721, -0.18, 0.744), (0.037, 0.734, 0.008), INK)
    _box(w, (0.90, -0.381, 0.977), (0.216, 0.331, 0.474), CERAMIC)
    _box(w, (0.781, -0.376, 1.024), (0.025, 0.242, 0.307), GRAPHITE)
    _box(w, (0.766, -0.376, 1.066), (0.01, 0.19, 0.153), INK)
    for i in range(5):
        _box(
            w,
            (0.76, -0.413 + 0.009 * i, 1.104 - 0.021 * i),
            (0.002, 0.080 + 0.018 * i, 0.006),
            TEAL,
            **DECOR,
        )
    for i, color in enumerate((RED, YELLOW, GREEN)):
        _round(w, (0.758, -0.44 + 0.066 * i, 0.940), 0.017, 0.022, color, "1 0 0")
    _round(w, (0.885, -0.32, 1.27), 0.019, 0.14, INK)
    _disk(w, (0.885, -0.32, 1.36), 0.033, 0.083, GREEN, name="cnc_status")
    # Return tray with four independent V supports.
    _box(w, (OUT, -0.375, 0.75), (0.218, 0.476, 0.02), TEAL)
    for y in SLOTS:
        for x in (OUT - 0.060, OUT + 0.060):
            _vee(w, x, y, 0.802)
    # Rectangular stock container with actual collision walls.
    _box(w, (0.723, 0.647, 0.720), (0.56, 0.095, 0.040), SILVER)
    _box(w, (0.730, 0.446, 0.744), (0.54, 0.488, 0.008), GRAPHITE)
    for s in (-1, 1):
        _box(w, (0.73, 0.446 + s * 0.240, 0.787), (0.54, 0.008, 0.078), TEAL)
        _box(w, (0.73 + s * 0.266, 0.446, 0.787), (0.008, 0.48, 0.078), TEAL)


def furnish(root: ET.Element, number: int, seed: int) -> list[str]:
    w = root.find("worldbody")
    motors = root.find("actuator")
    assert w is not None and motors is not None
    _tool(w, motors)
    # Long blanks have a square milled shank and two circular journals.
    for i, x in enumerate((0.516, 0.636, 0.710, 0.78, 0.9)):
        body = _body(
            w,
            LONG[i],
            (x, (0.512 if i >= 3 else 0.39) + 0.011 * (-1) ** i, 0.773),
            math.pi / 2 + (0.044 if i % 2 else -0.05),
        )
        _box(body, (0, 0, 0), (0.152, 0.046, 0.05), METAL, mass=".095")
        for s in (-1, 1):
            _disk(body, (0.094 * s, 0.0, 0.0), 0.024, 0.036, METAL, "1 0 0", 0.018)
    # Crossed stock. Both layers settle freely under gravity before the first move.
    variant = 1 if seed == 42 else -1
    for i, (x, y, z, a) in enumerate(
        (
            (X, 0.0, Z - 0.0028, 0.0),
            (0.576, 0.329, 0.824, 0.069),
            (0.84, 0.514, 0.824, -0.11),
            (0.576, 0.45, 0.824, -0.078),
        )
    ):
        k = STOCK[i]
        # Reverse the angle of the far blank. The near pair rests across the
        # ends of the long flats, where changing the angle can cause roll-off.
        body = _body(w, k, (x, y, z), a * variant if i == 2 else a)
        _box(body, (0.0, 0.0, 0.0), (0.08, 0.046, 0.044), SILVER, mass=".038")
        for s in (-1, 1):
            _disk(body, (0.060 * s, 0.0, 0.0), 0.025, 0.040, METAL, "1 0 0", 0.018)
            _disk(body, (0.0802 * s, 0.0, 0.0), 0.008, 0.00045, GRAPHITE, "1 0 0")
        _disk(
            body,
            (-0.06, 0.0, 0.0),
            0.02515,
            0.013,
            GREEN if i == 0 else (0.36, 0.41, 0.46),
            "1 0 0",
            name="finish_" + k,
        )
    return [*STOCK, *LONG]


def _in_chuck(r: Rig, k: str) -> bool:
    b = r.d.body(k)
    x, y, z = b.xpos
    return bool(
        abs(x - X) < 0.0035 and abs(y) < 0.003 and abs(z - Z) < 0.005 and abs(b.xmat[0]) > 0.998
    )


def before_step(r: Rig) -> None:
    e = r.extra
    if not e:
        e.update(
            done=[],
            phase="ready",
            last=-1.0,
            fault=False,
            fallen=False,
            depth=[],
            closing=0.0,
            steps=0,
            approach=set(),
            inserted=set(),
            extracted=set(),
            max_error=0.0,
            door=0.0,
            motors=[r.m.actuator(k).id for k in EXTRAS],
            jaw_ids=[r.m.body(k).id for k in EXTRAS[1:]],
            status=r.m.geom("cnc_status").id,
        )
    close = e["closing"]
    r.d.ctrl[e["motors"]] = (STROKE * e["door"], 0.0188 * close, 0.0016 * close, 0.0016 * close)


def _clamped(r: Rig, k: str) -> bool:
    b = r.m.body(k).id
    sides = set()
    for a, c in r.d.contact.geom:
        x, y = r.bodies[a], r.bodies[c]
        if x == b:
            sides.add(y)
        elif y == b:
            sides.add(x)
    return set(r.extra["jaw_ids"]) <= sides


def after_step(r: Rig) -> None:
    e = r.extra
    e["steps"] += 1
    if r.warming or e["steps"] % 5:
        return
    t = r.elapsed
    if any(r.d.xpos[i, 2] < 0.734 for i in r.items):
        e["fallen"] = True
    phase = e["phase"]
    if phase == "ready":
        # A part dropped into the nest cannot count as a spindle insertion.
        # Journal must pass the open jaws horizontally with the grip maintained.
        for key, sides in r.contacts.items():
            if len(sides) != 2 or key not in STOCK:
                continue
            body = r.d.body(key)
            x, y, z = body.xpos
            if abs(y) > 0.012 or abs(z - Z) > 0.017 or abs(body.xmat[0]) < 0.994:
                continue
            if 0.760 < x < 0.829:
                if key == "ready" or key in e["done"]:
                    e["extracted"].add(key)
                else:
                    e["approach"].add(key)
            if key in e["approach"] and x >= X - 0.0035:
                e["inserted"].add(key)
        if not r.grasped or r.contacts or e["fault"]:
            return
        tip = r.d.site_xpos[r.arm.site]
        if tip[0] > 0.62 and abs(tip[1]) < 0.24 and tip[2] < 1.32:
            return
        for k in SHORT:
            if k not in e["done"] and k in e["inserted"] and r.lifts[k] > 0.042 and _in_chuck(r, k):
                e.update(
                    phase="cycle",
                    active=k,
                    last=t,
                    caption="Fermeture de la porte et serrage du mandrin",
                )
                r.m.geom_rgba[e["status"], :3] = YELLOW
                return
        return
    k = e["active"]
    dt = t - e["last"]
    e["door"] = max(0.0, min(1.0, dt / 0.9, (4.0 - dt) / 0.9))
    e["closing"] = max(0.0, min(1.0, (dt - 0.95) / 0.4, (2.95 - dt) / 0.4))
    if 1.55 <= dt < 2.55:
        e["max_error"] = max(e["max_error"], abs(X - r.d.body(k).xpos[0]))
        if not _in_chuck(r, k) or r.d.joint("door").qpos[0] < STROKE - 0.002 or not _clamped(r, k):
            e["fault"] = True
            r.m.geom_rgba[e["status"], :3] = RED
        e["caption"] = "Cycle du tour · contrôle du serrage"
    if 2.98 < dt < 3.08 and not e["fault"]:
        e["caption"] = "Desserrage et ouverture de la porte"
        r.m.geom("finish_" + k).rgba[:3] = GREEN
    if dt >= 4.28:
        e.update(phase="ready", caption="Tour disponible")
        if not e["fault"]:
            e["done"].append(k)
            e["depth"].append(round(1000 * (r.d.body(k).xpos[0] + HALF - 0.923), 2))
            r.m.geom_rgba[e["status"], :3] = GREEN


def _pick(r: Rig, k: str) -> None:
    pos = r.d.body(k)
    x, y, z = pos.xpos.tolist()
    angle = math.atan2(pos.xmat[3], pos.xmat[0])

    def move(h: float) -> None:
        a = (angle - r.snapshot()["robot"][2]) / 2
        r.robot.move_arm(x, y, h, [0.0, -math.sin(a), math.cos(a), 0.0], "robot")

    move(1.05)
    move(z)
    r.robot.close_gripper()
    if r.snapshot()["bilateral"] != [k]:
        raise RuntimeError(f"Prise perdue {k}")
    move(1.05)


def _unload(r: Rig, k: str, y: float) -> None:
    r.extra["caption"] = "Déchargement du mandrin"
    r.move(X, 0.0, 1.074)
    r.move(X, 0.0, float(r.d.body(k).xpos[2]))
    r.robot.close_gripper()
    if r.snapshot()["bilateral"] != [k]:
        raise RuntimeError("Déchargement impossible")
    r.move(X, 0.0, Z + 0.011)
    r.move(0.674, 0.0, Z + 0.011)
    r.move(0.62, 0.0, 1.05)
    r.extra["caption"] = "Rangement sur le plateau de sortie"
    r.move(OUT, y, 1.05)
    r.move(OUT, y, 0.807)
    r.robot.open_gripper()
    r.move(OUT, y, 1.05)


def reference(r: Rig) -> None:
    _unload(r, "ready", SLOTS[-1])
    for i, k in enumerate(SHORT):
        r.extra["caption"] = f"Prélèvement de l’ébauche courte {i + 1} sur 3"
        # Clear the solid enclosure before reaching around its left cheek.
        if i == 1:
            r.move(0.578, 0.5, 1.05)
        _pick(r, k)
        if i == 1:
            r.move(0.578, 0.5, 1.05)
            r.move(0.578, 0.0, 1.05)
        r.move(0.68, 0.0, 1.05)
        r.extra["caption"] = "Alignement et insertion dans le tour"
        r.move(0.68, 0.0, Z + 0.011)
        r.move(X, 0.0, Z + 0.011)
        r.move(X, 0.0, Z - 0.001)
        r.robot.open_gripper()
        r.move(X, 0.0, 1.08)
        r.move(0.571, 0.0, 1.03)
        r.wait(4.4)
        if k not in r.extra["done"]:
            raise RuntimeError("Cycle incomplet")
        _unload(r, k, SLOTS[2 - i])
    r.robot.move_arm_to_pose("stow")


def verdict(r: Rig) -> dict[str, Any]:
    e = r.extra
    delivered = []
    for y in SLOTS:
        for k in ["ready", *e["done"]]:
            b = r.d.body(k)
            if (
                k in e["extracted"]
                and abs(b.xpos[0] - OUT) < 0.012
                and abs(b.xpos[1] - y) < 0.005
                and abs(b.xpos[2] - 0.802) < 0.004
                and abs(b.xmat[0]) > 0.998
                and np.linalg.norm(b.cvel) < 0.025
            ):
                delivered.append(k)
    intact = all(
        0.475 < r.d.body(k).xpos[0] < 0.986
        and 0.215 < r.d.body(k).xpos[1] < 0.562
        and 0.747 < r.d.body(k).xpos[2] < 0.83
        for k in LONG
    )
    return dict(
        success=set(delivered) == set(STOCK)
        and intact
        and not e["fault"]
        and not e["fallen"]
        and e["phase"] == "ready",
        cycles=len(e["done"]),
        delivered=len(delivered),
        long_stock_preserved=intact,
        fault=e["fault"],
        fallen=e["fallen"],
        insertion_mm=e["depth"],
        extracted=len(e["extracted"]),
        axial_error_mm=round(float(e["max_error"]) * 1000, 3) if e["done"] else None,
    )
