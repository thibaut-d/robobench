"""Freely moving round stock, passive saddles and an instrumented press."""

from __future__ import annotations

from math import cos, pi, radians, sin
from typing import TYPE_CHECKING, Any
from xml.etree import ElementTree as ET

import numpy as np

from robobench.mj.scenes import DECOR, _box, _xyz
from robobench.mj.tidy import _line
from robobench.v4 import rollers as old
from robobench.v4.rollers import (
    AXIS,
    COLOR,
    DARK,
    DIM,
    GRAPHITE,
    GREEN,
    JIG_Y,
    KINDS,
    MID,
    OFFSET,
    OUT,
    RACK,
    RED,
    ROWS,
    SILVER,
    TABLE,
    YELLOW,
    _assembled,
    _clear,
    _inspect,
    _light,
    _ready,
)
from robobench.v4.rollers import before_step as before_step

if TYPE_CHECKING:
    from robobench.v4.runtime import Rig

LIFT = 0.012
REJECT = (0.640, 0.755)
RACK_SEATS = tuple((x, y) for y in ROWS for x in OUT)
SENSORS = ("fixture", "left_seat", "center_seat", "right_seat", "clear")
LIGHTS = (*old.LIGHTS, *SENSORS)


def cylinder(p: ET.Element, x: float, r: float, length: float, mass: float) -> None:
    ET.SubElement(
        p,
        "geom",
        type="cylinder",
        pos=_xyz((x, 0, 0)),
        size=f"{r} {length / 2}",
        zaxis="1 0 0",
        mass=str(mass),
        group="3",
        solref=".005 1",
    )


def shell(p: ET.Element, series: str) -> None:
    radius, _, pin = DIM[series]
    cylinder(p, 0, radius, 0.052, 0.063)
    # A hollow socket cannot be modelled as a solid convex cylinder.
    # A segmented annulus leaves room for the retaining balls behind the lip.
    for sign in (-1, 1):
        for i in range(12):
            a = i * pi / 6
            for x, length, clearance in ((0.043, 0.006, 0.0025), (0.033, 0.014, 0.0042)):
                inner = pin + clearance
                outer = radius * cos(pi / 12)
                mid = (inner + outer) / 2
                _box(
                    p,
                    (sign * x, -sin(a) * mid, cos(a) * mid),
                    (length, 2 * radius * sin(pi / 12), outer - inner),
                    SILVER,
                    quat=_xyz4(a),
                    mass=str(0.016 / 24),
                    group="3",
                    solref=".005 1",
                )


def _xyz4(a: float) -> str:
    return f"{cos(a / 2)} {sin(a / 2)} 0 0"


def saddle(p: ET.Element, x: float, y: float, z: float, radius: float, width: float) -> None:
    # Each facet is tangent to the circular seat. Short flared lips guide entry.
    # z is the nominal axis. The low edge leaves the equator free for the pads.
    if p.tag == "worldbody":
        _box(p, (x, y, TABLE + LIFT * 0.42), (width, 0.032, LIFT * 0.84), GRAPHITE)
    for sign in (-1, 1):
        # More vertical clearance below the gripper for the smaller cartridges.
        small = radius <= 0.025
        edge = radians(45 if small else 50)
        tip = 0.09 if small else 0.17
        bevel = radians(32)
        lead = 0.00065 if small else 0.002
        dy = radius * (sin(edge) + tip * cos(edge)) + lead * cos(bevel) + 0.001 * sin(bevel)
        dz = radius * (-cos(edge) + tip * sin(edge)) + lead * sin(bevel) - 0.001 * cos(bevel)
        _box(
            p,
            (x, y + sign * dy, z + dz),
            (width, 2 * lead, 0.002),
            SILVER,
            quat=_xyz4(sign * bevel),
            mass="0",
            solref=".005 1",
        )
        for deg in (10, 30, 45 if small else 50):
            angle = sign * radians(deg)
            length = radius * (0.38 if deg < 45 else 2 * tip)
            dist = radius + 0.0015
            _box(
                p,
                (x, y + dist * sin(angle), z - dist * cos(angle)),
                (width, length, 0.003),
                GRAPHITE,
                quat=_xyz4(angle),
                mass=".001",
                solref=".005 1",
                priority="1",
                friction=".23 .002 .0001",
            )


def fixture(p: ET.Element, series: str) -> None:
    radius, bearing, _ = DIM[series]
    _box(p, (0, 0, 0.014), (0.199, 0.062, 0.028), COLOR[series], mass=".1", solref=".005 1")
    for s in (-1, 1):
        for x, r, width in ((s * 0.032, radius, 0.016), (s * 0.074, bearing, 0.044)):
            h = AXIS - TABLE - r - 0.003 - 0.028
            _box(p, (x, 0, 0.028 + h / 2), (width, 0.042, h), GRAPHITE, mass=".003")
            saddle(p, x, 0, AXIS - TABLE, r, width)


def _reject_bin(w: ET.Element) -> None:
    """Fixed side tray on two brackets. The roller rests freely on the insert."""
    x, y = REJECT
    red = (0.84, 0.035, 0.025)
    for sign in (-1, 1):
        _box(w, (x + sign * 0.083, 0.727, TABLE - 0.025), (0.026, 0.274, 0.026), GRAPHITE)
        _box(w, (x + sign * 0.083, 0.609, TABLE - 0.065), (0.026, 0.038, 0.115), GRAPHITE)
    _box(w, (x, y, TABLE - 0.006), (0.24, 0.24, 0.012), red, name="reject_floor")
    for sign in (-1, 1):
        side = "near" if sign < 0 else "far"
        _box(
            w,
            (x + sign * 0.115, y, TABLE + 0.042),
            (0.010, 0.24, 0.084),
            red,
            name="reject_end_" + side,
        )
        _box(
            w,
            (x, y + sign * 0.115, TABLE + 0.042),
            (0.22, 0.010, 0.084),
            red,
            name="reject_side_" + side,
        )
        saddle(w, x + sign * 0.023, y, TABLE + LIFT + DIM["B"][0], DIM["B"][0], 0.014)
    # The inclined label faces the mast. It stays in the scene after unloading.
    tilt = radians(35)
    plate = ET.SubElement(
        w,
        "body",
        name="reject_label",
        pos=_xyz((x - 0.14, y, TABLE + 0.055)),
        quat=f"{cos(tilt / 2)} 0 {sin(tilt / 2)} 0",
    )
    _box(plate, (0, 0, 0), (0.008, 0.238, 0.084), red)
    _box(plate, (-0.0045, 0, 0), (0.001, 0.213, 0.066), (1, 1, 1), **DECOR)
    _line(plate, "REBUT", -0.004, 1, 0.0, 0.0, 0.062)


def furnish(root: ET.Element, number: int, seed: int) -> list[str]:
    names = old.furnish(root, number, seed)
    w = root.find("worldbody")
    assert w is not None
    for ram in old.EXTRAS:
        face = w.find(f"body[@name='{ram}']/geom")
        assert face is not None
        face.set("size", ".005 .010 .010")
    for name in names:
        body = w.find(f"body[@name='{name}']")
        assert body is not None
        series = name[-1] if name.startswith("jig") else name[-2]
        for g in body.findall("geom"):
            if name.startswith("jig") or g.get("group") == "3":
                body.remove(g)
        if name.startswith("jig"):
            fixture(body, series)
            continue
        x, y, z = map(float, body.attrib["pos"].split())
        body.set("pos", _xyz((x, y, z + LIFT)))
        radius, bearing, pin = DIM[series]
        if name.startswith("core"):
            shell(body, series)
            for s in (-1, 1):
                saddle(w, x + s * 0.023, y, z + LIFT, radius, 0.013)
        else:
            side = 1 if name.startswith("right") else -1
            cylinder(body, 0, bearing, 0.022, 0.018)
            cylinder(body, -side * 0.021, pin, 0.020, 0.006)
            if name == ("rightB0" if seed == 42 else "leftB0"):
                cylinder(body, side * 0.014, 0.017, 0.006, 0.002)
            saddle(w, x, y, z + LIFT, bearing, 0.021)
    # Match the entire B row to the A row without changing the historical v4 scene.
    old_pos = _xyz((OUT[2], ROWS[1], 0.7402))
    (marker,) = [
        g for g in w.findall("geom") if g.get("pos") == old_pos and g.get("contype") == "0"
    ]
    marker.set("rgba", _xyz(COLOR["B"]) + " 1")
    _reject_bin(w)
    for i, (x, y) in enumerate(RACK_SEATS):
        for s in (-1, 1):
            saddle(
                w,
                x + s * 0.023,
                y,
                TABLE + LIFT + DIM["A" if i < 3 else "B"][0],
                DIM["A" if i < 3 else "B"][0],
                0.014,
            )
    # End stops, lateral locators, and angled lead-ins outside the central grasp.
    for s in (-1, 1):
        _box(w, (MID + s * 0.104, 0, TABLE + 0.009), (0.006, 0.048, 0.018), SILVER)
        for t in (-1, 1):
            _box(w, (MID + t * 0.080, s * 0.035, TABLE + 0.006), (0.028, 0.005, 0.012), SILVER)
            _box(
                w,
                (MID + t * 0.080, s * 0.037, TABLE + 0.016),
                (0.028, 0.005, 0.010),
                YELLOW,
                quat=_xyz4(-s * 0.45),
            )
    # Readable from the mast, above the order and quality lamps.
    _box(w, (1.108, 0, 1.061), (0.038, 0.248, 0.060), old.INK)
    for j, key in enumerate(SENSORS):
        _box(
            w,
            (1.085, 0.048 * (2 - j), 1.061),
            (0.009, 0.036, 0.036),
            DARK,
            name=key,
            **DECOR,
        )
    return names


def _near(r: Rig, k: str, x: float, y: float, z: float, tol: float = 0.005) -> bool:
    item = r.d.body(k)
    a, b, c = item.xpos
    return bool(
        abs(a - x) < tol
        and abs(b - y) < min(tol, 0.004)
        and abs(c - z) < 0.002
        and abs(item.xmat[0]) > 0.997
        and (not k.startswith("jig") or item.xmat[8] > 0.997)
    )


def _seats(r: Rig) -> list[str | None]:
    s = r.extra
    series = s["priority"]
    other = "B" if series == "A" else "A"
    jig = "jig" + series
    fixture_ok = (
        _near(r, jig, MID, 0, TABLE, 0.0045)
        and _ready(r, jig)
        and _near(r, "jig" + other, RACK[other], JIG_Y, TABLE, 0.010)
    )
    available = [
        k for k in r.items.values() if k not in s["used"] and k[-2] == series and _ready(r, k)
    ]
    core = next(
        (k for k in available if k.startswith("core") and _near(r, k, MID, 0, AXIS, 0.003)), None
    )

    def bearing(side: int) -> str | None:
        return next(
            (
                k
                for k in available
                if not k.startswith("core")
                and _near(r, k, MID + side * OFFSET, 0, AXIS, 0.0075)
                and (r.d.body(k).xmat[0] > 0) == (k.startswith("left") == (side == -1))
            ),
            None,
        )

    return [jig if fixture_ok else None, bearing(-1), core, bearing(1)]


def _placed(r: Rig, batch: dict[str, Any]) -> bool:
    k = batch["parts"][0]
    series = k[-2]
    slots = (
        (REJECT,) if not batch["accepted"] else RACK_SEATS[:3] if series == "A" else RACK_SEATS[3:]
    )
    return any(_near(r, k, x, y, TABLE + LIFT + DIM[series][0], 0.014) for x, y in slots)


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
        )
    if r.warming or r.elapsed < s["next_check"]:
        return
    s["next_check"] = r.elapsed + 0.019
    seats = _seats(r)
    clear = _clear(r) and not r.contacts
    for label, good in zip(SENSORS, [*seats, clear], strict=True):
        r.m.geom(label).rgba[:3] = GREEN if good else DARK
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
            # Inspect the entire urgent lot even if the defective cartridge is picked last.
            count = len(s["batches"])
            if count in (1, 4):
                s["priority"] = "B" if count == 1 else "A"
                s["last_change"] = r.elapsed
                _light(r, "order", COLOR[s["priority"]])
            elif count == 6:
                _light(r, "order", DARK)
        return
    if not clear or not all(seats):
        return
    parts = [str(seats[i]) for i in (2, 1, 3)]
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


def reference(r: Rig) -> None:
    old = ""
    urgent = ("B0", "B1", "B2") if r.seed == 42 else ("B2", "B1", "B0")
    for uid in ("A0", *urgent, "A1", "A2"):
        series = uid[0]
        if not np.allclose(r.m.geom("order").rgba[:3], COLOR[series]):
            raise RuntimeError(f"Série inattendue avant {uid}")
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
        signal = r.m.geom("quality").rgba[:3]
        if np.allclose(signal, GREEN):
            row = RACK_SEATS[:3] if series == "A" else RACK_SEATS[3:]
            # Qualify both ends of each rack across the two stock orientations.
            if r.seed == 43:
                row = row[::-1]
            x, y = row[r.extra["approved"].count(series)]
            r.extra["caption"] = "Expédition du galet " + series
        elif np.allclose(signal, RED):
            x, y = REJECT
            r.extra["caption"] = "Galet refusé · dépose au bac REBUT"
        else:
            raise RuntimeError(f"Contrôle en attente {uid}")
        _transfer(r, "core" + uid, x, y, TABLE + LIFT + DIM[series][0])
        if r.extra["pending"]:
            raise RuntimeError(f"Dépose non conforme {uid}")
    if not np.allclose(r.m.geom("order").rgba[:3], DARK):
        raise RuntimeError("Ordre de fabrication encore actif")


def _transfer(r: Rig, k: str, x: float, y: float, z: float) -> None:
    a, b, c = r.snapshot()["objects"][k]
    pinch = 0.025 if k.startswith("jig") else 0.006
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
