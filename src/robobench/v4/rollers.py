"""Horizontal twin-ram roller assembly. All products, cartridges and tooling are free."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from xml.etree import ElementTree as ET

import numpy as np

from robobench.mj.scenes import DECOR, STEEL, _box, _xyz
from robobench.scenes import V
from robobench.v3.factory import CERAMIC, GRAPHITE, INK, SILVER, YELLOW, _cabinet

if TYPE_CHECKING:
    from .runtime import Rig

PROMPT = (
    "Fabrique trois galets turquoise A. Un ordre urgent de deux galets violets B arrivera "
    "en cours de production. Suis la couleur du voyant de priorité et reprends la série interrompue. "
    "Place le gabarit correspondant entre les vérins, puis le corps au centre et les deux "
    "roulements de même série aux extrémités, embouts vers le corps. La presse démarre "
    "quand la zone est dégagée. Après contrôle, dépose le galet complet sur sa couleur "
    "si le voyant de contrôle est vert. Isole tout refus sur la zone rouge et remplace-le."
)
LIGHTS = ("order", "quality", "order_repeat", "quality_repeat")
TABLE = 0.740
MID = 0.75
JIG_Y = 0.165
RACK = {"A": 0.555, "B": 0.945}
COLOR = {"A": (0.06, 0.68, 0.65), "B": (0.62, 0.27, 0.87)}
RED = (0.96, 0.14, 0.08)
GREEN = (0.15, 0.84, 0.30)
DARK = (0.075, 0.116, 0.147)
UIDS = ("A0", "A1", "A2", "B0", "B1", "B2")
KINDS = ("core", "left", "right")
STOCK = (-0.485, -0.318, -0.151)
OUT = (0.545, 0.75, 0.955)
ROWS = (0.331, 0.496)
OFFSET = 0.081
AXIS = 0.816
EXTRAS = ("ram_l", "ram_r")
AT_HOME = 0.112
TARGET = 0.051
# Radii of the outer cylinder, cartridge and stem, in metres.
DIM = {"A": (0.030, 0.021, 0.010), "B": (0.035, 0.025, 0.014)}


def _round(p: ET.Element, x: float, z: float, r: float, h: float, col: V) -> None:
    ET.SubElement(
        p,
        "geom",
        type="cylinder",
        pos=_xyz((x, 0, z)),
        size=f"{r} {h / 2}",
        zaxis="1 0 0",
        rgba=_xyz(col) + " 1",
        contype=DECOR["contype"],
        conaffinity=DECOR["conaffinity"],
        mass=DECOR["mass"],
        group=DECOR["group"],
    )


def _solid(
    p: ET.Element, x: float, y: float, z: float, w: float, d: float, h: float, mass: float
) -> None:
    _box(p, (x, y, z), (w, d, h), STEEL, mass=str(mass), solref=".005 1", group="3")


def _core(p: ET.Element, series: str) -> None:
    d, _, pin = DIM[series]
    # The internal web limits the insertion depth. Four rails approximate each socket.
    _solid(p, 0, 0, 0, 0.052, d * 2, d * 2, 0.063)
    hole = pin + 0.0025
    for s in (-1, 1):
        for a in (-1, 1):
            b = a * (d + hole) / 2
            _solid(p, s * 0.043, b, 0, 0.006, d - hole, 2 * hole, 0.002)
            _solid(p, s * 0.033, b + a * 0.0017, 0, 0.014, d - hole - 0.0034, 2 * hole, 0.002)
            _solid(p, s * 0.036, 0, b - a * 0.00075, 0.020, d * 2, d - hole + 0.0015, 0.004)
        _round(p, s * 0.041, 0, d + 0.0002, 0.006, SILVER)
        _round(p, s * 0.046, 0, hole, 0.001, DARK)
    _round(p, 0, 0, d, 0.092, COLOR[series])
    for i in range(-2, 3):
        _round(p, i * 0.014, 0, d + 0.0003, 0.0018, INK)


def _bearing(p: ET.Element, side: int, series: str, bad: bool) -> None:
    _, d, pin = DIM[series]
    _solid(p, 0, 0, 0, 0.022, d * 2, d * 2, 0.018)
    _solid(p, -side * 0.021, 0, 0, 0.020, pin * 2, pin * 2, 0.006)
    # Spring-loaded retaining balls retract under the socket lips during pressing.
    # They are independent sliders, not a weld or a switchable constraint.
    for sign in (-1, 1):
        catch = ET.SubElement(p, "body", pos=_xyz((-side * 0.023, sign * (pin - 0.002), 0)))
        ET.SubElement(
            catch,
            "joint",
            type="slide",
            axis=f"0 {sign} 0",
            stiffness="1200",
            damping="2",
            armature=".003",
        )
        ET.SubElement(
            catch,
            "geom",
            type="sphere",
            size=".006",
            mass=".001",
            rgba=_xyz(DARK) + " 1",
            priority="2",
            friction=".09 .0001 .0001",
            solref=".004 1",
        )
    _round(p, -side * 0.021, 0, pin, 0.020, SILVER)
    _round(p, 0, 0, d, 0.022, SILVER)
    _round(p, 0, 0, d + 0.0002, 0.006, COLOR[series])
    _round(p, side * 0.011, 0, d * 0.84, 0.001, DARK)
    _round(p, side * 0.0115, 0, d * 0.55, 0.001, CERAMIC)
    _round(p, side * 0.012, 0, d * 0.32, 0.001, INK)
    if bad:
        # A sleeve protrudes six millimetres. It contacts the ram early.
        _solid(p, side * 0.014, 0, 0, 0.006, 0.034, 0.034, 0.002)
        _round(p, side * 0.014, 0, 0.017, 0.006, SILVER)
        _round(p, side * 0.017, 0, 0.009, 0.001, DARK)


def _fixture(p: ET.Element, series: str) -> None:
    shell, bearing, _ = DIM[series]
    _box(p, (0, 0, 0.018), (0.199, 0.062, 0.036), COLOR[series], mass=".10", solref=".005 1")
    for s in (-1, 0, 1):
        h = AXIS - TABLE - (bearing if s else shell) - 0.036
        _box(
            p,
            (s * 0.074, 0, 0.036 + h / 2),
            (0.044 if s else 0.088, 0.062, h),
            GRAPHITE,
            mass=".010",
            solref=".005 1",
        )


def _press(w: ET.Element, act: ET.Element) -> None:
    for s, key in zip((-1, 1), EXTRAS, strict=True):
        x = MID + s * 0.221
        _box(w, (x, 0, 0.767), (0.144, 0.103, 0.054), GRAPHITE)
        _box(w, (x, 0, AXIS), (0.136, 0.082, 0.080), YELLOW)
        for a in (-1, 1):
            _box(w, (x + a * 0.058, 0, AXIS), (0.016, 0.09, 0.09), INK)
        ram = ET.SubElement(
            w, "body", name=key, pos=_xyz((MID + s * AT_HOME, 0, AXIS)), gravcomp="1"
        )
        ET.SubElement(ram, "joint", name=key, type="slide", axis=f"{-s} 0 0", damping="1")
        ET.SubElement(act, "position", name=key, joint=key, kp="2300", kv="28", forcerange="-22 22")
        _box(ram, (s * 0.005, 0, 0), (0.010, 0.034, 0.034), INK, mass=".1")
        _round(ram, s * 0.043, 0, 0.010, 0.068, SILVER)
    _box(w, (1.126, 0, 0.856), (0.025, 0.056, 0.232), GRAPHITE)
    _box(w, (1.108, 0, 0.975), (0.038, 0.248, 0.112), INK)
    for y, k, col in ((0.058, "order", COLOR["A"]), (-0.058, "quality", DARK)):
        _box(w, (1.085, y, 0.975), (0.009, 0.094, 0.069), col, name=k)
        _box(
            w,
            (MID, y * 1.52, TABLE + 0.001),
            (0.14, 0.036, 0.002),
            col,
            name=k + "_repeat",
            **DECOR,
        )


def furnish(root: ET.Element, number: int, seed: int) -> list[str]:
    w = root.find("worldbody")
    motors = root.find("actuator")
    assert w is not None and motors is not None
    _cabinet(w)
    _press(w, motors)
    names = []

    def free(key: str, pos: V) -> ET.Element:
        b = ET.SubElement(w, "body", name=key, pos=_xyz(pos))
        ET.SubElement(b, "freejoint")
        names.append(key)
        return b

    for i, uid in enumerate(UIDS):
        series = uid[0]
        x = 0.50 + 0.105 * (i if seed == 42 else 5 - i)
        for j, k in enumerate(KINDS):
            h = DIM[series][0 if not j else 1]
            p = free(k + uid, (x, STOCK[j], TABLE + h))
            if j:
                _bearing(
                    p, -1 if j == 1 else 1, series, uid == "B0" and j == (1 if seed == 43 else 2)
                )
            else:
                _core(p, series)
    for y in STOCK:
        _box(w, (0.77, y, 0.7402), (0.646, 0.111, 0.0004), GRAPHITE, **DECOR)
        for s in (-1, 1):
            _box(w, (0.77, y + s * 0.067, 0.746), (0.650, 0.008, 0.012), INK)
    for series, x in RACK.items():
        _fixture(free("jig" + series, (x, JIG_Y, TABLE)), series)
        _box(w, (x, JIG_Y, 0.7402), (0.210, 0.114, 0.0004), COLOR[series], **DECOR)
    for i in range(6):
        col = COLOR["A"] if i < 3 else COLOR["B"] if i < 5 else RED
        _box(w, (OUT[i % 3], ROWS[i // 3], 0.7402), (0.188, 0.128, 0.0004), col, **DECOR)
    return names


def _transfer(r: Rig, k: str, x: float, y: float, z: float) -> None:
    a, b, c = r.snapshot()["objects"][k]
    pinch = 0.025 if k.startswith("jig") else 0.017 if k.startswith("coreB") else 0.006
    r.move(a, b, 0.993)
    r.move(a, b, c + pinch)
    r.robot.close_gripper()
    r.move(a, b, 0.993)
    if k not in r.snapshot()["bilateral"]:
        raise RuntimeError(f"Prise perdue {k}")
    r.move(x, y, 0.993)
    dx, dy, dz = r.d.site_xpos[r.arm.site] - r.d.body(k).xpos
    r.move(float(x + dx), float(y + dy), float(z + dz + 0.0017))
    r.robot.open_gripper()
    r.move(float(x + dx), float(y + dy), 0.993)


def _light(r: Rig, key: str, color: V) -> None:
    for label in (key, key + "_repeat"):
        r.m.geom(label).rgba[:3] = color


def _near(r: Rig, k: str, x: float, y: float, z: float, tol: float = 0.005) -> bool:
    item = r.d.body(k)
    a, b, c = item.xpos
    return bool(
        abs(a - x) < tol
        and abs(b - y) < tol
        and abs(c - z) < 0.0017
        and abs(item.xmat[0]) > 0.997
        and item.xmat[8] > 0.997
    )


def _ready(r: Rig, k: str) -> bool:
    return k in r.grasped and r.lifts[k] > 0.03


def _load(r: Rig) -> list[str] | None:
    """Identify freely interchangeable bearings in the two seats, not their order of use."""
    state = r.extra
    core = next(
        (
            "core" + u
            for u in UIDS
            if "core" + u not in state["used"] and _near(r, "core" + u, MID, 0, AXIS, 0.002)
        ),
        None,
    )
    if core is None:
        return None
    series = core[-2]
    other = "B" if series == "A" else "A"
    if not (
        _near(r, "jig" + series, MID, 0, TABLE, 0.004)
        and _ready(r, "jig" + series)
        and _near(r, "jig" + other, RACK[other], JIG_Y, TABLE, 0.010)
    ):
        return None
    parts = [core]
    for side in (-1, 1):
        for name in state["bearings"]:
            if name in state["used"] or name[-2] != series:
                continue
            if _near(r, name, MID + side * OFFSET, 0, AXIS, 0.003):
                if (r.d.body(name).xmat[0] > 0) != (name.startswith("left") == (side == -1)):
                    return None
                parts.append(name)
                break
    if len(parts) != 3 or not all(_ready(r, k) for k in parts):
        return None
    return parts


def _assembled(r: Rig, parts: list[str]) -> bool:
    base = r.d.body(parts[0])
    for key in parts[1:]:
        piece = r.d.body(key)
        x, y, z = base.xmat.reshape(3, 3).T @ (piece.xpos - base.xpos)
        if not (
            0.053 < abs(x) < 0.062
            and abs(y) < 0.005
            and abs(z) < 0.005
            and abs(base.xmat.reshape(3, 3)[:, 0] @ piece.xmat.reshape(3, 3)[:, 0]) > 0.98
        ):
            return False
    return True


def _placed(r: Rig, batch: dict[str, Any]) -> bool:
    k = batch["parts"][0]
    series = k[-2]
    slots = (5,) if not batch["accepted"] else (0, 1, 2) if series == "A" else (3, 4)
    return any(_near(r, k, OUT[i % 3], ROWS[i // 3], TABLE + DIM[series][0], 0.014) for i in slots)


def _clear(r: Rig) -> bool:
    # Monitor the actual moving volume, irrespective of how the arm retracts.
    ids = r.extra["robot"]
    centers = r.d.geom_xpos[ids]
    aabb = r.m.geom_aabb[ids]
    rot = r.d.geom_xmat[ids].reshape(-1, 3, 3)
    mid = centers + np.einsum("ijk,ik->ij", rot, aabb[:, :3])
    extent = np.einsum("ijk,ik->ij", np.abs(rot), aabb[:, 3:])
    return not np.any((np.abs(mid - [MID, 0, AXIS]) < extent + [0.121, 0.055, 0.064]).all(axis=1))


def before_step(r: Rig) -> None:
    s = r.extra
    if not s or not s["active"]:
        return
    t = r.elapsed - s["start"]
    travel = max(0.0, min(TARGET, t * 0.060, (2.25 - t) * 0.060))
    for k in EXTRAS:
        r.d.ctrl[r.m.actuator(k).id] = travel


def _inspect(r: Rig) -> None:
    s = r.extra
    current = s["active"]
    t = r.elapsed - s["start"]
    if not _clear(r):
        s["violation"] = True
    if 1.0 < t < 1.3:
        s["force"].append([float(r.d.actuator(k).force[0]) for k in EXTRAS])
        s["stroke"].append([float(r.d.joint(k).qpos[0]) for k in EXTRAS])
    if t < 2.35:
        return
    stroke = 1000 * np.mean(s["stroke"], axis=0)
    loads = np.mean(s["force"], axis=0)
    seated = _assembled(r, current)
    accepted = bool(abs(stroke.mean() - 45.5) < 1.5 and np.min(loads) > 4 and seated)
    if not seated or np.min(loads) < 4:
        s["violation"] = True
    batch = dict(
        parts=current,
        stroke_mm=stroke.round(3).tolist(),
        force_n=loads.round(2).tolist(),
        accepted=accepted,
        carried=False,
    )
    s["pending"] = batch
    s["active"] = None
    _light(r, "quality", GREEN if accepted else RED)
    s["caption"] = "Contrôle conforme" if accepted else "Course insuffisante · pièce refusée"


def after_step(r: Rig) -> None:
    s = r.extra
    if not s:
        s.update(
            active=None,
            pending=None,
            batches=[],
            used=set(),
            priority="A",
            stable=0.0,
            violation=False,
            next_check=0.0,
            approved=[],
            changes=[],
            last_change=None,
            robot=np.flatnonzero(r.robot_mask & (r.m.geom_contype != 0)),
            bearings=[k for k in r.items.values() if not k.startswith(("core", "jig"))],
        )
    if r.warming or r.elapsed < s["next_check"]:
        return
    s["next_check"] = r.elapsed + 0.019
    if s["active"]:
        _inspect(r)
        return
    if len(s["batches"]) == 6:
        if not r.contacts and all(
            _placed(r, p) and _assembled(r, p["parts"]) for p in s["batches"]
        ):
            s["stable"] += 0.020
        else:
            s["stable"] = 0.0
        return
    if s["pending"]:
        batch = s["pending"]
        key = batch["parts"][0]
        if not _assembled(r, batch["parts"]):
            s["violation"] = True
        if len(r.contacts.get(key, set())) == 2 and r.d.body(key).xpos[2] > 0.9:
            batch["carried"] = True
        if batch["carried"] and not r.contacts and _placed(r, batch):
            s["batches"].append(batch)
            s["pending"] = None
            _light(r, "quality", DARK)
            if batch["accepted"]:
                s["approved"].append(key[-2])
                if len(s["approved"]) in (1, 3):
                    s["priority"] = "B" if len(s["approved"]) == 1 else "A"
                    s["last_change"] = r.elapsed
                    _light(r, "order", COLOR[s["priority"]])
        return
    if r.contacts:
        return
    parts = _load(r)
    if parts is None or not _clear(r):
        return
    if parts[0][-2] != s["priority"]:
        s["violation"] = True
    if s["last_change"] is not None:
        s["changes"].append(round(r.elapsed - s["last_change"], 3))
        s["last_change"] = None
    s["used"].update(parts)
    s.update(
        active=parts,
        start=r.elapsed,
        force=[],
        stroke=[],
        caption="Emmanchement des deux roulements",
    )
    _light(r, "quality", YELLOW)


def verdict(r: Rig) -> dict[str, Any]:
    s = r.extra
    done = s["batches"]
    rejected = [p for p in done if not p["accepted"]]
    isolated = len(rejected) == 1 and _placed(r, rejected[0])
    ok = (
        s["stable"] >= 2
        and not s["violation"]
        and len(s["changes"]) == 2
        and s["approved"] == list("ABBAA")
        and isolated
        and not r.contacts
        and not r.collisions
        and all(_ready(r, k) for k in r.items.values())
    )
    return dict(
        success=bool(ok),
        sequence=[p["parts"][0][4:] for p in done],
        approved=s["approved"],
        accepted=len(s["approved"]),
        isolated=isolated,
        changeover_s=s["changes"],
        violation=s["violation"],
        cycles=done,
        stable_seconds=s["stable"],
    )


def reference(r: Rig) -> None:
    old = ""
    for uid in ("A0", "B0", "B1", "B2", "A1", "A2"):
        series = uid[0]
        if old != series:
            if old:
                r.extra["caption"] = (
                    "Urgence · passage à la série B" if series == "B" else "Reprise de la série A"
                )
                _transfer(r, "jig" + old, RACK[old], JIG_Y, TABLE)
            r.extra["caption"] = "Mise en place du gabarit " + series
            _transfer(r, "jig" + series, MID, 0, TABLE)
            old = series
        for k, offset, caption in zip(
            KINDS,
            (0.0, -OFFSET, OFFSET),
            ("Corps du galet", "Premier roulement", "Second roulement"),
            strict=True,
        ):
            r.extra["caption"] = caption + " · série " + series
            _transfer(r, k + uid, MID + offset, 0, AXIS)
        r.wait(2.6)
        q = r.extra["pending"]
        if not q:
            raise RuntimeError(f"Presse indisponible {uid}")
        if q["accepted"]:
            slot = r.extra["approved"].count(series) + (3 if series == "B" else 0)
            r.extra["caption"] = "Expédition du galet " + series
        else:
            slot = 5
            r.extra["caption"] = "Course insuffisante · isoler le refus"
        _transfer(r, "core" + uid, OUT[slot % 3], ROWS[slot // 3], TABLE + DIM[series][0])
        if r.extra["pending"]:
            raise RuntimeError(f"Dépose non conforme {uid}")
