"""An extension of the two planted rows of v4 mission 20."""

import math
from xml.etree import ElementTree as ET

from robobench.mj.model import compose, node
from robobench.mj.scenes import DECOR, _box, _style, _xyz
from robobench.v3.field import BED, field, leaves
from robobench.v3.operations import _body, _disk
from robobench.v4 import lettuce

DEPTH = 0.040
SURFACE = BED + DEPTH
GRIP = 0.105
PITCH = 1.56
STATIONS = (0.0, PITCH, 2 * PITCH)
WEEDS = tuple(f"weed{i}" for i in range(6))
ROOT = (0.27, 0.14, 0.052)
GREEN = (0.27, 0.49, 0.08)


def tray(root: ET.Element) -> None:
    # Reuse the complete v4 mounting, base plate and rim without its initial contents.
    donor = ET.Element("mujoco")
    chassis = ET.SubElement(ET.SubElement(donor, "worldbody"), "body", name="chassis")
    lettuce.furnish(donor, 20, 42)
    real = node(root, "worldbody/body[@name='chassis']")
    real.extend(chassis)
    for rim in real.findall("geom"):
        if (rim.get("name") or "").startswith("rail"):
            x, y, _ = rim.get("pos", "").split()
            a, b, _ = rim.get("size", "").split()
            rim.set("pos", f"{x} {y} .545")
            rim.set("size", f"{a} {b} .055")


def plant(w: ET.Element, k: str, x: float, y: float, phase: float) -> None:
    b = _body(w, k, (x, y, BED + 0.0002))
    if k.startswith("crop"):
        _box(b, (0.0, 0.0, 0.022), (0.056, 0.056, 0.044), ROOT, mass=".093", name=k + "_plug")
        _disk(b, (0.0, 0.0, 0.054), 0.013, 0.028, GREEN, mass=0.006, name=k + "_stem")
        ET.SubElement(
            b,
            "geom",
            type="sphere",
            size=".036",
            pos="0 0 .081",
            rgba=".24 .51 .095 1",
            mass=".023",
            name=k + "_heart",
        )
        leaves(b, (0.0, 0.0, 0.060), 0.108, phase, 11)
        leaves(b, (0.0, 0.0, 0.083), 0.072, phase + 0.5, 9)
        return
    _box(b, (0.0, 0.0, 0.021), (0.032, 0.032, 0.042), ROOT, mass=".029", name=k + "_root")
    _disk(b, (0.0, 0.0, 0.074), 0.016, 0.064, (0.33, 0.51, 0.103), mass=0.017, name=k + "_neck")
    _disk(b, (0.0, 0.0, 0.120), 0.004, 0.04, (0.36, 0.55, 0.09), mass=0.002, name=k + "_stalk")
    for j in range(10):
        a = j * 2.4 + phase
        dx, dy = math.cos(a), math.sin(a)
        h = 0.25 + 0.16 * (j % 3)
        ET.SubElement(
            b,
            "geom",
            DECOR,
            type="ellipsoid",
            pos=_xyz((0.031 * dx, 0.031 * dy, 0.061 + 0.031 * h)),
            size=".040 .008 .0026",
            xyaxes=_xyz((dx, dy, h)) + " " + _xyz((-dy, dx, 0.0)),
            rgba=".105 .33 .14 1",
        )
    for j in range(9):
        a = math.tau * j / 9
        dx, dy = math.cos(a), math.sin(a)
        ET.SubElement(
            b,
            "geom",
            DECOR,
            type="ellipsoid",
            pos=_xyz((0.011 * dx, 0.011 * dy, 0.14)),
            size=".011 .005 .003",
            xyaxes=_xyz((dx, dy, 0.31)) + " " + _xyz((-dy, dx, 0.0)),
            rgba="1 .78 .035 1",
        )
    _disk(b, (0.0, 0.0, 0.14), 0.008, 0.007, (1.0, 0.42, 0.01))


def build(seed: int) -> ET.Element:
    root = compose("room")
    w = node(root, "worldbody")
    _style(root, node(root, "asset"), w, "bench")
    field(root, 20)
    # Replace the neighbouring heads only over the working length of bed +1.
    for geom in w.findall("geom[@type='ellipsoid']"):
        x, y, z = map(float, geom.get("pos", "").split())
        if 0.50 < x < 1.23 and -0.61 < y < 3.86 and z < 0.31:
            w.remove(geom)
    tray(root)
    slots = lettuce.slots(seed)
    for row, (x, start) in enumerate((slots[3], slots[0])):
        points = [(start + 0.26 * j, f"crop{row}_{j}", 0.033) for j in range(-2, 15)]
        for idx, station in enumerate(STATIONS):
            y = start + 0.13 * (1 if not row else -1) + station
            shift = ([0.0, -0.021, 0.009] if row == 0 else [0.012, 0.0, -0.018])[idx]
            points.append((y + shift, WEEDS[2 * idx + row], 0.022))
        edge = -0.60

        def soil(cx: float, cy: float, width: float, length: float) -> None:
            _box(
                w,
                (cx, cy, BED + DEPTH / 2),
                (width, length, DEPTH),
                (1.0, 1.0, 1.0),
                material="loam",
            )

        for y, key, h in sorted(points):
            assert y - h > edge
            soil(x, (edge + y - h) / 2, 0.248, y - h - edge)
            for sign in (-1, 1):
                soil(x + sign * (0.124 + h) / 2, y, 0.124 - h, 2 * h)
            plant(w, key, x, y, y * 6 + row)
            edge = y + h
        soil(x, (edge + 3.89) / 2, 0.248, 3.89 - edge)
    return root
