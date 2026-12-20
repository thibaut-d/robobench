"""A three-sided roll cage on a differential drive and two food aisles."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any
from xml.etree import ElementTree as ET

import numpy as np

from robobench.mj.scenes import DECOR, _box, _xyz
from robobench.v3.factory import GRAPHITE, INK, SILVER, TEAL, YELLOW
from robobench.v3.operations import _body, _disk

if TYPE_CHECKING:
    from .runtime import Rig

PROMPT = (
    "Charge les dix colis des deux convoyeurs sur le chariot, avec les boissons lourdes en bas "
    "et sans poser de charge sur les fruits ni les œufs. Il doit desservir le frais, "
    "puis l’épicerie, puis les boissons. Dégage le bras pour le laisser partir. "
    "Rejoins le premier arrêt à gauche du quai. Au feu vert, dépose les quatre colis "
    "frais (fruits et œufs) sur le comptoir vert sans déplacer les autres."
)
LIGHTS = ("roll_light",)
X, AISLE, TURN = 0.75, 1.66, 2.18
DECK, BELT = 0.685, 0.72
RADIUS, TRACK = 0.063, 0.232
SLOTS = (-0.153, -0.051, 0.051, 0.153)
ROUTE = ((TURN, 0.0, 0.0), (TURN, AISLE, math.pi / 2), (X, AISLE, math.pi))
MILK = (0.97, 0.94, 0.82)
KRAFT = (0.79, 0.57, 0.32)
GREEN = (0.24, 0.63, 0.24)
RED = (0.89, 0.13, 0.07)
BLUE = (0.04, 0.39, 0.78)
# Key, dimensions, mass (kg), package colour and name. The products are miniatures.
GOODS = {
    "water": ((0.09, 0.062, 0.056), 0.129, BLUE, "Boissons"),
    "tin": ((0.087, 0.058, 0.054), 0.104, RED, "Conserves"),
    "grain": ((0.082, 0.055, 0.068), 0.057, YELLOW, "Céréales"),
    "fruit": ((0.076, 0.052, 0.048), 0.064, GREEN, "Fruits"),
    "eggs": ((0.072, 0.049, 0.054), 0.043, MILK, "Œufs"),
}
KEYS = tuple(k + str(i) for k in GOODS for i in (0, 1))
FRESH = tuple(k for k in KEYS if k[:-1] in ("eggs", "fruit"))
OTHER = tuple(k for k in KEYS if k not in FRESH)


def _goods(w: ET.Element, key: str, x: float, y: float) -> None:
    kind = key[:-1]
    (a, b, c), mass, color, _ = GOODS[kind]
    body = _body(w, key, (x, y, BELT + c / 2))
    _box(body, (0.0, 0.0, 0.0), (a, b, c), color, mass=str(mass), name=key + "_shell")
    # Solid packed envelopes, with recessed artwork on top. No overhang at supports.
    for sign in (-1, 1):
        for z in (-0.38, 0.38):
            _box(body, (0.0, sign * (b / 2 + 0.0002), c * z), (a, 0.0003, 0.007), KRAFT, **DECOR)
        _box(body, (sign * (a / 2 + 0.0002), 0.0, 0.0), (0.0003, b * 0.72, c * 0.44), MILK, **DECOR)
        for q in range(7):
            _box(
                body,
                (sign * (a / 2 + 0.00045), (q - 3) * 0.003, 0.0),
                (0.0002, 0.001 + (q % 3) * 0.0004, 0.012),
                INK,
                **DECOR,
            )
    if kind == "grain":
        for x0 in (-0.017, 0.0, 0.017):
            _box(body, (x0, 0.0, c / 2 + 0.0002), (0.002, 0.038, 0.0004), KRAFT, **DECOR)
            for s in (-1, 1):
                for i in range(3):
                    _box(
                        body,
                        (x0 + s * 0.0035, -0.008 + i * 0.008, c / 2 + 0.0005),
                        (0.005, 0.011, 0.0006),
                        MILK,
                        euler=f"0 0 {-s * 0.64}",
                        **DECOR,
                    )
    else:
        _box(body, (0.0, 0.0, c / 2 + 0.0001), (a - 0.004, b - 0.004, 0.0002), INK, **DECOR)
        for dx in (-a * 0.30, 0.0, a * 0.30):
            for dy in (-b * 0.213, b * 0.213):
                z = c / 2
                top = {
                    "fruit": (0.94, 0.24, 0.055),
                    "eggs": (0.97, 0.82, 0.59),
                    "water": (0.54, 0.84, 0.99),
                    "tin": SILVER,
                }[kind]
                _disk(body, (dx, dy, z + 0.0002), b * 0.192, 0.0004, top)
                if kind in ("water", "tin"):
                    _disk(
                        body,
                        (dx, dy, z + 0.00055),
                        b * (0.095 if kind == "water" else 0.15),
                        0.0003,
                        BLUE if kind == "water" else GRAPHITE,
                    )
                elif kind == "fruit":
                    _box(
                        body,
                        (dx + 0.003, dy + 0.004, z + 0.00055),
                        (0.006, 0.004, 0.0004),
                        GREEN,
                        euler="0 0 .45",
                        **DECOR,
                    )


def _roll(w: ET.Element, motors: ET.Element) -> None:
    body = _body(w, "roll", (X, 0.0, 0.0))
    _box(body, (0.0, 0.0, 0.119), (0.46, 0.19, 0.102), INK, mass="18")
    _box(body, (0.0, 0.0, 0.175), (0.43, 0.18, 0.01), YELLOW, mass=".45")
    _box(body, (0.0, 0.0, 0.405), (0.108, 0.105, 0.455), GRAPHITE, mass="1.8")
    _box(body, (0.0, 0.0, 0.644), (0.19, 0.168, 0.044), SILVER, mass=".6")
    _box(body, (0.0, 0.0, DECK - 0.010), (0.484, 0.224, 0.020), TEAL, mass="1.5", name="deck")
    for s in (-1, 1):
        # Springless ball transfers at the two ends of the vehicle.
        ball = ET.SubElement(body, "body", pos=_xyz((s * 0.191, 0.0, 0.043)))
        ET.SubElement(ball, "joint", type="ball", damping=".0005")
        ET.SubElement(
            ball,
            "geom",
            type="sphere",
            size=".043",
            mass=".31",
            rgba=".12 .15 .19 1",
            solref=".006 1",
        )
        name = "roll_" + ("L" if s == 1 else "R")
        wheel = ET.SubElement(body, "body", name=name, pos=_xyz((0.0, s * TRACK / 2, RADIUS)))
        ET.SubElement(
            wheel, "joint", name=name, type="hinge", axis="0 1 0", armature=".002", damping=".002"
        )
        ET.SubElement(
            wheel,
            "geom",
            type="cylinder",
            size=f"{RADIUS} .009",
            mass=".45",
            quat="1 1 0 0",
            rgba=".06 .08 .095 1",
            solref=".006 1",
            friction="1 .002 .0001",
        )
        _disk(wheel, (0.0, s * 0.011, 0.0), 0.041, 0.004, SILVER, "0 1 0")
        _box(wheel, (0.0, s * 0.014, 0.021), (0.009, 0.002, 0.025), INK, **DECOR)
        ET.SubElement(
            motors,
            "velocity",
            name=name,
            joint=name,
            kv="5",
            forcelimited="true",
            forcerange="-3 3",
        )
        # A low wire cage, with solid perimeter posts and rails plus fine mesh.
        for x in (-0.235, 0.235):
            _box(body, (x, s * 0.107, DECK + 0.10), (0.012, 0.012, 0.20), SILVER, mass=".063")
        for z in (0.018, 0.105, 0.198):
            _box(body, (0.0, s * 0.107, DECK + z), (0.47, 0.007, 0.007), SILVER, mass=".035")
        for x in range(-10, 11):
            _box(
                body, (x * 0.021, s * 0.107, DECK + 0.107), (0.002, 0.002, 0.177), GRAPHITE, **DECOR
            )
        for j in range(1, 6):
            _box(
                body,
                (0.0, s * 0.107, DECK + 0.018 + j * 0.03),
                (0.47, 0.002, 0.002),
                GRAPHITE,
                **DECOR,
            )
    for z in (0.018, 0.105, 0.198):
        _box(body, (0.235, 0.0, DECK + z), (0.007, 0.214, 0.007), SILVER, mass=".02")
    for i in range(-4, 5):
        _box(body, (0.235, i * 0.021, DECK + 0.107), (0.002, 0.002, 0.177), GRAPHITE, **DECOR)
    _box(
        body,
        (0.229, 0.101, DECK + 0.211),
        (0.028, 0.028, 0.024),
        YELLOW,
        name="roll_light",
        **DECOR,
    )


def _stand(w: ET.Element, y: float, fresh: bool) -> None:
    _box(w, (X, y, BELT - 0.023), (0.59, 0.185, 0.046), GREEN if fresh else GRAPHITE)
    for x in (-0.245, 0.245):
        _box(w, (X + x, y, 0.341), (0.039, 0.162, 0.682), SILVER)
        _box(w, (X + x, y, 0.045), (0.063, 0.194, 0.09), INK)
    for s in (-1.0, 1.0):
        _box(w, (X, y + s * 0.09, BELT - 0.025), (0.595, 0.012, 0.047), MILK if fresh else TEAL)
    if not fresh:
        for i in range(-13, 14):
            _box(w, (X + i * 0.021, y, BELT + 0.0001), (0.016, 0.16, 0.0002), SILVER, **DECOR)
    else:
        _box(w, (X, y + 0.119, 0.49), (0.61, 0.054, 0.98), GREEN)
        for i in range(3):
            _box(w, (X, y + 0.09, 0.826 + 0.035 * i), (0.56, 0.003, 0.008), MILK, **DECOR)


def furnish(root: ET.Element, number: int, seed: int) -> list[str]:
    w = root.find("worldbody")
    motors = root.find("actuator")
    assert w is not None and motors is not None
    _roll(w, motors)
    for i, y in enumerate((-0.344, 0.344)):
        _stand(w, y, False)
        order = (
            ("grain", "water", "fruit", "tin", "eggs")
            if (seed + i) % 2 == 0
            else ("eggs", "tin", "grain", "fruit", "water")
        )
        for j, kind in enumerate(order):
            _goods(w, kind + str(i), X + (j - 2) * 0.103, y)
    _stand(w, AISLE + 0.36, True)
    # Dashed guide lane from loading to the fresh counter.
    for i in range(7):
        for y in (0.0, AISLE):
            _box(w, (X + i * 0.20, y, 0.0009), (0.127, 0.023, 0.0003), MILK, **DECOR)
        _box(w, (TURN, 0.19 + i * 0.20, 0.0009), (0.023, 0.127, 0.0003), MILK, **DECOR)
    return list(KEYS)


def _profile(u: float) -> tuple[float, float]:
    u = max(0.0, min(1.0, u))
    return u**3 * (10 + u * (-15 + 6 * u)), 30 * u * u * (1 - u) ** 2


def before_step(r: Rig) -> None:
    s = r.extra
    if "start" not in s or "braked" in s:
        return
    t = r.d.time - s["start"]
    i = min(2, int(t / 7))
    x, y, a = ROUTE[i]
    x0, y0, _ = ROUTE[i - 1] if i else (X, 0.0, 0.0)
    elapsed = t - i * 7
    f, v = _profile(elapsed / 4.2)
    p = s["body"].xpos
    rot = s["body"].xmat
    heading = math.atan2(rot[3], rot[0])
    ex = x0 + f * (x - x0) - p[0]
    ey = y0 + f * (y - y0) - p[1]
    forward = math.cos(a) * ex + math.sin(a) * ey
    cross = math.cos(a) * ey - math.sin(a) * ex
    speed = math.hypot(x - x0, y - y0) * v / 4.2 + 3 * forward
    spin = 0.0
    if elapsed >= 4.2 and i < 2:
        f, v = _profile((elapsed - 4.2) / 2.8)
        a += f * math.pi / 2
        spin = v * math.pi / 5.6
        speed = 0.0
        cross = 0.0
    spin += 4 * ((a - heading + math.pi) % (2 * math.pi) - math.pi) + 5 * cross
    for j, diff in enumerate((-1, 1)):
        r.d.ctrl[s["motors"][j]] = (speed + diff * spin * TRACK / 2) / RADIUS


def _local(r: Rig) -> np.ndarray:
    b = r.extra["body"]
    return (r.d.xpos[r.extra["ids"]] - b.xpos) @ b.xmat.reshape(3, 3)


def _contained(r: Rig, p: np.ndarray) -> np.ndarray:
    s = r.extra
    rot = s["body"].xmat.reshape(3, 3)
    rel = rot.T @ r.d.xmat[s["ids"]].reshape(-1, 3, 3)
    half = (np.abs(rel) @ s["half"][:, :, None])[:, :, 0]
    return (
        (np.abs(p[:, 0]) + half[:, 0] < 0.234)
        & (np.abs(p[:, 1]) + half[:, 1] < 0.105)
        & (p[:, 2] - half[:, 2] >= DECK - 0.003)
        & (p[:, 2] + half[:, 2] < DECK + 0.201)
        & (rel[:, 2, 2] > 0.99)
    )


def after_step(r: Rig) -> None:
    s = r.extra
    if "body" not in s:
        ids = np.asarray([r.m.body(k).id for k in KEYS])
        cats = np.zeros(r.m.nbody, np.int8)
        cats[ids] = [2 if k in FRESH else 1 for k in KEYS]
        s.update(
            body=r.d.body("roll"),
            ids=ids,
            half=np.asarray([GOODS[k[:-1]][0] for k in KEYS]) / 2,
            cats=cats[r.m.geom_bodyid],
            motors=[r.m.actuator("roll_" + k).id for k in ("L", "R")],
            damage=False,
            disrupted=False,
            fallen=False,
            ready=0,
            shift=0.0,
            drift=0.0,
            distance=0.0,
            peak_speed=0.0,
            stable=0.0,
            unloaded=set(),
            rehandled=set(),
            delivered=0,
            speed=0.0,
        )
    c = r.d.contact
    a, b = s["cats"][c.geom].T
    nz = c.frame[:, 2]
    if np.any(((a == 2) & (b > 0) & (nz > 0.75)) | ((b == 2) & (a > 0) & (nz < -0.75))):
        s["damage"] = True
    if r.d.xpos[s["ids"], 2].min() < 0.62:
        s["fallen"] = True
    if "start" not in s:
        # Clearance over the roll cage, or withdrawal outside the departure lane.
        x, y, z = r.d.site_xpos[r.arm.site]
        obstructed = x > X - 0.36 and abs(y) < 0.23 and z < DECK + 0.27
        if len(r.grasped) < 10 or r.contacts or obstructed:
            s["ready"] = 0
            return
        pos = _local(r)
        if not _contained(r, pos).all() or np.max(pos[:2, 2]) > DECK + 0.031:
            s["ready"] = 0
            return
        s["ready"] += 1
        if s["ready"] >= 180:
            s.update(
                start=r.d.time,
                poses=pos,
                prev=s["body"].xpos.copy(),
                caption="Départ vers le rayon frais",
            )
        return
    body = s["body"]
    if "braked" not in s:
        pos = _local(r)
        shift = float(np.linalg.norm(pos - s["poses"], axis=1).max())
        s["drift"] = max(s["drift"], shift)
        if r.contacts or not _contained(r, pos).all():
            s["disrupted"] = True
        length = math.dist(body.xpos[:2], s["prev"][:2])
        s["distance"] += length
        s["speed"] = length / r.m.opt.timestep
        s["peak_speed"] = max(s["peak_speed"], s["speed"])
        s["prev"][:] = body.xpos
        t = r.d.time - s["start"]
        if t >= 16.1:
            s["caption"] = "Freinage du chariot"
        elif t >= 14:
            s["caption"] = "Approche du comptoir"
        elif t >= 11.2:
            s["caption"] = "Virage vers le quai de déchargement"
        elif t >= 7:
            s["caption"] = "Le robot rejoint le rayon frais"
        elif t >= 4.2:
            s["caption"] = "Premier virage"
        if (
            t >= 18.8
            and math.dist(body.xpos[:2], (X, AISLE)) < 0.021
            and body.xmat[0] < -0.999
            and s["speed"] < 0.002
        ):
            s["braked"] = pos[:6]
            r.d.ctrl[s["motors"]] = 0.0
            r.m.geom("roll_light").rgba[:3] = (0.08, 0.99, 0.29)
            s["caption"] = "Arrêt au rayon frais"
        return
    s["shift"] = max(s["shift"], float(np.linalg.norm(_local(r)[:6] - s["braked"], axis=1).max()))
    for key, sides in r.contacts.items():
        if len(sides) == 2:
            if key in OTHER:
                s["rehandled"].add(key)
            else:
                s["unloaded"].add(key)
    s["delivered"] = 0
    for k in s["unloaded"]:
        obj = r.d.body(k)
        a, b, h = GOODS[k[:-1]][0]
        dx, dy, _ = np.abs(obj.xmat.reshape(3, 3)) @ np.array([a, b, h]) / 2
        x, y, z = obj.xpos
        if (
            obj.xmat[8] < 0.995
            or abs(x - X) + dx > 0.295
            or abs(y - AISLE - 0.36) + dy > 0.092
            or abs(z - BELT - h / 2) > 0.002
        ):
            continue
        if k not in r.contacts:
            s["delivered"] += 1
    if not r.contacts and s["delivered"] == len(FRESH):
        s["stable"] += r.m.opt.timestep
    else:
        s["stable"] = 0.0


def verdict(r: Rig) -> dict[str, Any]:
    s = r.extra
    ok = (
        s["stable"] >= 2
        and not s["damage"]
        and not s["disrupted"]
        and not s["fallen"]
        and not s["rehandled"]
        and s["shift"] < 0.006
        and s["drift"] < 0.01
        and s["distance"] > 4.4
        and s["peak_speed"] > 0.4
        and _contained(r, _local(r))[:6].all()
        and all(v > 0.035 for v in r.lifts.values())
        and not r.contacts
        and not r.collisions
    )
    return dict(
        success=bool(ok),
        loaded="start" in s,
        braked="braked" in s,
        distance_m=s["distance"],
        peak_speed_m_s=s["peak_speed"],
        first_handled=s["delivered"],
        regrasps=len(s["rehandled"]),
        transport_drift_m=s["drift"],
        remaining_shift_m=s["shift"],
        fallen=s["fallen"],
        fragile_loaded=s["damage"],
        violation=s["damage"]
        or s["fallen"]
        or s["disrupted"]
        or bool(s["rehandled"])
        or s["shift"] >= 0.006
        or s["drift"] >= 0.01,
    )


def _transfer(r: Rig, key: str, x: float, y: float, surface: float) -> None:
    u, v, z = r.d.body(key).xpos.tolist()
    r.move(u, v, 0.998)
    r.move(u, v, z + GOODS[key[:-1]][0][2] / 2 - 0.022)
    r.robot.close_gripper()
    r.move(u, v, 0.998)
    if r.snapshot()["bilateral"] != [key]:
        raise RuntimeError(f"Prise perdue {key} {r.contacts}")
    r.move(x, y, 0.998)
    offset = r.d.site_xpos[r.arm.site, 2] - r.d.body(key).xpos[2]
    r.move(x, y, float(surface + GOODS[key[:-1]][0][2] / 2 + offset + 0.003))
    r.robot.open_gripper()
    r.move(x, y, 0.998)


def reference(r: Rig) -> None:
    slots = {"water": (3, 0), "tin": (2, 1), "grain": (3, 0), "fruit": (2, 1), "eggs": (3, 0)}
    for k in KEYS:
        kind = k[:-1]
        r.extra["caption"] = GOODS[kind][3] + " · chargement du chariot"
        z = DECK + {"grain": 0.056, "eggs": 0.124, "fruit": 0.054}.get(kind, 0.0)
        col = slots[kind][int(k[-1])]
        _transfer(r, k, float(r.d.body("roll").xpos[0] + SLOTS[col]), 0.0, z)
    r.robot.move_arm_to_pose("stow")
    r.face(math.pi / 2)
    r.robot.move_forward(AISLE)
    r.face(0.0)
    for _ in range(2400):
        if "braked" in r.extra:
            break
        r.step()
    if "braked" not in r.extra:
        raise RuntimeError(f"Chariot non arrivé {verdict(r)}")
    for j, k in enumerate(FRESH):
        r.extra["caption"] = GOODS[k[:-1]][3] + " · déchargement du frais"
        _transfer(r, k, X + SLOTS[j], AISLE + 0.36, BELT)
    r.extra["caption"] = "Rayon frais approvisionné"
