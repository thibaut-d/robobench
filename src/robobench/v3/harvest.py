"""A contact-triggered opposing shear and locally breakable fruit pedicels."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from robobench.mj.scenes import _box, _xyz

if TYPE_CHECKING:
    from .runtime import Rig

RIPE = ("fruit_a", "fruit_c")
FRUITS = {
    "fruit_a": (0.72, 0.175, 0.89),
    "fruit_b": (0.72, 0.0, 0.90),
    "fruit_c": (0.72, -0.175, 0.89),
}
RED = (0.94, 0.09, 0.028)
GREEN = (0.23, 0.66, 0.05)
LEAF = (0.045, 0.32, 0.052)
STEEL = (0.60, 0.66, 0.71)
TRAY = (0.12, 0.34, 0.48)
CUT_FORCE = 1.2
TEAR_FORCE = 28.0


def furnish(root: ET.Element, number: int, seed: int) -> list[str]:
    world = root.find("worldbody")
    palm = root.find(".//body[@name='grip_base']")
    actuator = root.find("actuator")
    equality = root.find("equality")
    assert world is not None and palm is not None and actuator is not None and equality is not None
    _box(world, (0.79, 0, 0.715), (0.70, 1.20, 0.05), (0.48, 0.35, 0.23))
    for x in (0.47, 1.10):
        for y in (-0.54, 0.54):
            _box(world, (x, y, 0.345), (0.04, 0.04, 0.69), STEEL)
    _box(world, (0.55, 0, 0.745), (0.186, 0.50, 0.010), TRAY, name="tray_floor")
    for side in (-1, 1):
        _box(
            world, (0.55 + side * 0.089, 0, 0.789), (0.008, 0.5, 0.078), TRAY, name=f"edge_x{side}"
        )
        _box(world, (0.55, side * 0.246, 0.789), (0.17, 0.008, 0.078), TRAY, name=f"edge_y{side}")
    # A red sample with a check, a green sample with a cross.
    _box(world, (0.83, 0.40, 0.854), (0.018, 0.285, 0.215), (0.9, 0.91, 0.86))
    for k, color in enumerate((RED, GREEN)):
        y = 0.462 - k * 0.126
        ET.SubElement(
            world,
            "geom",
            type="sphere",
            size=".037",
            pos=_xyz((0.821, y, 0.884)),
            rgba=_xyz(color) + " 1",
        )
        strokes = (
            [(0.027, 0.808, 0.009, 0.791), (0.009, 0.791, -0.027, 0.833)]
            if k == 0
            else [(0.023, 0.786, -0.023, 0.833), (0.023, 0.833, -0.023, 0.786)]
        )
        for y1, z1, y2, z2 in strokes:
            ET.SubElement(
                world,
                "geom",
                type="capsule",
                fromto=f".816 {y + y1} {z1} .816 {y + y2} {z2}",
                size=".005",
                rgba=".01 .01 .01 1",
            )
    # Foreground foliage obscures part of the eastern cluster from the aisle.
    _box(world, (0.45, -0.2033, 0.900), (0.012, 0.012, 0.32), LEAF, name="vine_foreground")
    ET.SubElement(
        world,
        "geom",
        type="ellipsoid",
        size=".011 .022 .021",
        pos=".45 -.2033 1.060",
        rgba=_xyz(LEAF) + " 1",
        name="leaf_foreground",
    )
    for key, (x, y, z) in FRUITS.items():
        color = RED if key in RIPE else GREEN
        body = ET.SubElement(world, "body", name=key, pos=_xyz((x, y, z)))
        ET.SubElement(body, "freejoint")
        ET.SubElement(
            body, "geom", type="cylinder", size=".026 .023", mass=".063", rgba=_xyz(color) + " 1"
        )
        ET.SubElement(
            body,
            "geom",
            type="ellipsoid",
            pos="0 0 .022",
            size=".026 .026 .007",
            mass="0",
            contype="0",
            conaffinity="0",
            rgba=_xyz(color) + " 1",
        )
        _box(world, (x + 0.155, y, 0.85), (0.02, 0.02, 0.22), LEAF, name=f"vine_{key}")
        for sign in (-1, 1):
            ET.SubElement(
                world,
                "geom",
                type="ellipsoid",
                size=".04 .015 .009",
                pos=_xyz((x + 0.145, y + 0.035 * sign, z + 0.054)),
                euler=f"0 0 {sign * 0.67}",
                rgba=_xyz(LEAF) + " 1",
                name=f"leaf_{key}_{sign}",
            )
        # A thin, cuttable segment, rigidly supported on the plant side.
        _box(
            world,
            (x + 0.091, y, z + 0.022),
            (0.126, 0.007, 0.007),
            (0.3, 0.57, 0.07),
            name=f"stem_{key}",
            solref=".005 1",
        )
        # A triangular set of local point constraints models the intact pedicel.
        # None of these connects a gripper to a fruit.
        for j, (dy, dz) in enumerate(((0, 0.025), (0.011, 0.013), (-0.011, 0.013))):
            ET.SubElement(
                equality,
                "connect",
                name=f"node_{key}_{j}",
                body1=key,
                anchor=_xyz((0.022, dy, dz)),
                solref=".007 1",
            )

    # The pinch site is 138 mm down the palm. With vertical jaws local -X is world +X.
    _box(palm, (-0.045, 0, 0.044), (0.056, 0.013, 0.012), STEEL)
    _box(palm, (-0.068, 0, 0.071), (0.009, 0.013, 0.053), STEEL)
    _box(palm, (-0.068, 0, 0.096), (0.012, 0.076, 0.008), STEEL)
    for sign in (-1, 1):
        name = f"blade_{sign}"
        blade = ET.SubElement(palm, "body", name=name, pos=_xyz((-0.068, sign * 0.028, 0.116)))
        ET.SubElement(
            blade,
            "joint",
            name=name,
            type="slide",
            axis=f"0 {-sign} 0",
            range="0 .026",
            limited="true",
            damping=".45",
        )
        _box(blade, (0, 0, -0.011), (0.008, 0.004, 0.014), STEEL, mass=".011")
        _box(
            blade,
            (0, 0, 0),
            (0.016, 0.004, 0.007),
            (0.31, 0.33, 0.36),
            name=name,
            mass=".008",
            solref=".005 1",
        )
        ET.SubElement(
            actuator,
            "position",
            name=name,
            joint=name,
            kp="1800",
            kv="10",
            ctrllimited="true",
            ctrlrange="0 .0255",
            forcelimited="true",
            forcerange="-9 9",
        )
    return list(FRUITS)


def before_step(r: Rig) -> None:
    e = r.extra
    if "nodes" not in e:
        e.update(
            nodes={key: [r.m.equality(f"node_{key}_{j}").id for j in range(3)] for key in FRUITS},
            stems={r.m.geom(f"stem_{key}").id: key for key in FRUITS},
            blades={r.m.geom(f"blade_{s}").id for s in (-1, 1)},
            drives=[r.m.actuator(f"blade_{s}").id for s in (-1, 1)],
            stable=0.0,
            start=None,
            armed=True,
            cycles=0,
            cut=[],
            torn=[],
            injury=False,
            peak=0.0,
            reaction=0.0,
            grip=0.0,
            tray=set(),
            dropped=False,
            force=np.empty(6),
        )
    # No identity or colour enters the trigger.
    held = any(len(pair) == 2 for pair in r.contacts.values())
    e["stable"] = e["stable"] + r.m.opt.timestep if held else 0.0
    if not held and r.d.ctrl[r.arm.grip] < 30:
        e["armed"] = True
    if e["stable"] >= 0.04 and e["armed"] and e["start"] is None:
        e.update(start=r.d.time, armed=False, cycles=e["cycles"] + 1)
    t = r.d.time - e["start"] if e["start"] is not None else 0.0
    r.d.ctrl[e["drives"]] = 0.0255 * max(0.0, min(1.0, t / 0.13, (0.35 - t) / 0.13))
    if t >= 0.35:
        e["start"] = None


def allow_contact(r: Rig, robot_geom: int, other_geom: int) -> bool:
    return robot_geom in r.extra["blades"] and other_geom in r.extra["stems"]


def after_step(r: Rig) -> None:
    e = r.extra
    contact: dict[str, dict[int, float]] = {}
    e["tray"].clear()
    for j, c in enumerate(r.d.contact):
        for a, b in (c.geom, c.geom[::-1]):
            bid = int(r.m.geom_bodyid[b])
            if a in e["blades"] and b in e["stems"]:
                mj.mj_contactForce(r.m, r.d, j, e["force"])
                f = float(e["force"][0])
                contact.setdefault(e["stems"][b], {})[int(a)] = f
                e["peak"] = max(e["peak"], f)
            if bid in r.items:
                if r.m.geom(a).name == "tray_floor":
                    e["tray"].add(r.items[bid])
                if r.m.geom_bodyid[a] in r.pads:
                    mj.mj_contactForce(r.m, r.d, j, e["force"])
                    e["grip"] = max(e["grip"], float(e["force"][0]))
                if r.m.geom(a).name.startswith(("leaf_", "vine_", "edge_")):
                    e["injury"] = True
    for key, ids in e["nodes"].items():
        if not r.d.eq_active[ids[0]]:
            z = r.d.body(key).xpos[2]
            if z < 0.766 or (z > 0.81 and key not in r.contacts):
                e["dropped"] = True
            continue
        forces = contact.get(key, {})
        cut = (
            e["start"] is not None
            and len(forces) == 2
            and min(forces.values()) > CUT_FORCE
            and min(r.d.joint(f"blade_{s}").qpos[0] for s in (-1, 1)) > 0.021
        )
        mask = (
            (r.d.efc_type == mj.mjtConstraint.mjCNSTR_EQUALITY)
            & (r.d.efc_id >= ids[0])
            & (r.d.efc_id <= ids[-1])
        )
        reaction = float(np.linalg.norm(r.d.efc_force[mask].reshape(-1, 3).sum(axis=0)))
        e["reaction"] = max(e["reaction"], reaction)
        if cut or reaction > TEAR_FORCE or math.dist(r.d.body(key).xpos, FRUITS[key]) > 0.008:
            r.d.eq_active[ids] = 0
            e["cut" if cut else "torn"].append(key)


def verdict(r: Rig) -> dict[str, Any]:
    e = r.extra
    packed = 0
    for k in RIPE:
        x, y, z = r.d.body(k).xpos
        packed += int(
            k in e["tray"]
            and abs(x - 0.55) < 0.057
            and abs(y) < 0.215
            and 0.771 < z < 0.775
            and abs(r.d.body(k).xmat[8]) > 0.98
            and np.linalg.norm(r.d.body(k).cvel) < 0.01
        )
    wrong = len(set(e["cut"]) - set(RIPE))
    return dict(
        success=bool(
            packed == len(RIPE)
            and set(e["cut"]) == set(RIPE)
            and not (e["torn"] or e["injury"] or e["dropped"] or r.contacts or r.collisions)
            and set(RIPE) <= r.grasped
        ),
        packed=packed,
        cut=len(e["cut"]),
        cycles=e["cycles"],
        off_target=wrong,
        torn=len(e["torn"]),
        peak_cut_n=e["peak"],
        peak_grip_n=e["grip"],
        peak_stem_n=e["reaction"],
        dropped=e["dropped"],
        plant_hit=e["injury"],
    )


def reference(r: Rig) -> None:
    for key in RIPE:
        x, y, z = FRUITS[key]
        r.move(x, y, 1.04)
        r.move(x, y, z)
        r.robot.close_gripper()
        r.wait(0.2)
        assert key in r.extra["cut"], verdict(r)
        r.move(0.55, y, z)
        r.move(0.55, y * 0.65, 0.777)
        r.robot.open_gripper()
        r.move(0.55, y * 0.65, 1.04)
