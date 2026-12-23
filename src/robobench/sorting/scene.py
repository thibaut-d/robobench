"""A fixed dry packaging batch and four positive picking bunkers."""

from dataclasses import dataclass
from itertools import groupby
from math import cos, pi, radians, sin, sqrt
from random import Random
from xml.etree import ElementTree as ET

from robobench.mj.model import compose, node
from robobench.mj.scenes import DECOR, _box, _style
from robobench.mj.tidy import _GLYPHS
from robobench.scenes import V
from robobench.v3.factory import CERAMIC, INK, SILVER, TEAL, YELLOW, hall
from robobench.v3.operations import _body, _disk

from . import line

BLUE = (0.044, 0.33, 0.79)
RED = (0.85, 0.13, 0.06)
BROWN = (0.59, 0.31, 0.1)
PAPER = (0.95, 0.91, 0.77)
ALU = (0.74, 0.79, 0.84)
PET = (0.23, 0.69, 0.79)
CONTROL = "control"
BINS = {
    "PET": (0.525, 0.54, BLUE),
    "PLAST": (0.525, 0.18, YELLOW),
    "MÉTAL": (0.525, -0.18, SILVER),
    "FIBRE": (0.525, -0.54, BROWN),
}


@dataclass(frozen=True)
class Piece:
    kind: str
    stream: str
    height: float
    grip: float
    color: V
    code: str = ""


BATCH = (
    Piece("bottle", "PET", 0.119, 0.086, PET, "PET"),
    Piece("carton", "FIBRE", 0.058, 0.038, BROWN),
    Piece("car", CONTROL, 0.057, 0, RED),
    Piece("pot", "PLAST", 0.069, 0.049, CERAMIC, "PS"),
    Piece("can", "MÉTAL", 0.093, 0.073, RED),
    Piece("flask", "PET", 0.111, 0.079, TEAL, "01"),
    Piece("coupling", CONTROL, 0.061, 0, SILVER),
    Piece("flat", "FIBRE", 0.023, 0.026, BROWN),
    Piece("pot", "PLAST", 0.069, 0.049, BLUE, "PP"),
    Piece("lid", "MÉTAL", 0.024, 0.026, ALU),
    Piece("composite", CONTROL, 0.052, 0, YELLOW),
    Piece("bottle", "PET", 0.119, 0.086, (0.29, 0.68, 0.48), "PET"),
    Piece("can", "MÉTAL", 0.093, 0.073, BLUE),
    Piece("pot", "PLAST", 0.069, 0.049, RED, "PS"),
    Piece("carton", "FIBRE", 0.058, 0.038, PAPER),
    Piece("unknown", CONTROL, 0.073, 0, (0.58, 0.39, 0.69)),
    Piece("crushed", "MÉTAL", 0.030, 0.026, (0.13, 0.48, 0.18)),
    Piece("sleeve", "FIBRE", 0.016, 0.025, PAPER),
    Piece("jug", "PET", 0.136, 0.116, (0.11, 0.58, 0.47), "01"),
    Piece("cap", "MÉTAL", 0.025, 0.027, ALU),
    Piece("carrier", "FIBRE", 0.081, 0.061, BROWN),
    Piece("pot", "PLAST", 0.069, 0.049, (0.92, 0.44, 0.03), "PP"),
    Piece("tube", "FIBRE", 0.035, 0.027, (0.87, 0.29, 0.12)),
    Piece("pot", "PLAST", 0.069, 0.049, (0.51, 0.79, 0.38), "PP"),
    Piece("pot", "PLAST", 0.069, 0.049, CERAMIC, "PS"),
    Piece("sleeve", "FIBRE", 0.016, 0.025, (0.62, 0.36, 0.15)),
    Piece("waist", "PET", 0.048, 0.030, (0.24, 0.43, 0.89), "PET"),
    Piece("car", CONTROL, 0.057, 0, (0.96, 0.63, 0.1)),
    Piece("coupling", CONTROL, 0.061, 0, SILVER),
    Piece("composite", CONTROL, 0.052, 0, RED),
)
KEYS = tuple(f"piece{i:02}" for i in range(len(BATCH)))


def mark(parent: ET.Element, word: str, x: float, y: float, z: float, width: float) -> None:
    pitch = width / (6 * len(word) + 1)
    glyphs = {**_GLYPHS, "0": (14, 17, 19, 21, 25, 17, 14), "1": (4, 12, 4, 4, 4, 4, 14)}
    _box(parent, (x, y, z), (9 * pitch, width, 0.0006), PAPER, **DECOR)
    for i, c in enumerate(word):
        for row, bits in enumerate(glyphs[c]):
            col = 0
            for value, run in groupby(f"{bits:05b}"):
                length = len(list(run))
                if value == "1":
                    dy = (3 * len(word) - 0.5 - 6 * i - col - length / 2) * pitch
                    _box(
                        parent,
                        (x + (3 - row) * pitch, y + dy, z + 0.0005),
                        (pitch, pitch * length, 0.0004),
                        (0.02, 0.04, 0.05),
                        **DECOR,
                    )
                col += length


def bin_box(
    w: ET.Element, name: str, x: float, y: float, sx: float, sy: float, low: float, top: float, c: V
) -> None:
    _box(w, (x, y, low - 0.012), (sx, sy, 0.024), INK, name=name + "_floor")
    for s in (-1, 1):
        _box(w, (x + s * (sx / 2 - 0.006), y, (top + low) / 2), (0.012, sy, top - low), c)
        _box(w, (x, y + s * (sy / 2 - 0.006), (top + low) / 2), (sx, 0.012, top - low), c)
    _box(w, (x, y, (low - 0.024) / 2), (sx * 0.92, sy * 0.94, low - 0.024), INK)
    if name != CONTROL:
        _box(w, (x - 0.086, y, top + 0.001), (0.046, sy, 0.008), c)
        mark(w, name, x - 0.086, y, top + 0.0055, 0.076 if name == "PET" else 0.13)


def furnish(b: ET.Element, p: Piece) -> None:
    h, c = p.height, p.color
    if p.kind == "jug":
        # Rectangular food-oil container. Both sides exceed the jaw opening.
        _box(b, (0.0, 0.0, 0.039), (0.107, 0.095, 0.078), c, mass=".042")
        _box(b, (0.010, 0.0, 0.082), (0.082, 0.069, 0.008), c, mass=".004")
        _disk(b, (0.021, 0.0, 0.105), 0.023, 0.038, c, mass=0.006)
        _disk(b, (0.021, 0.0, 0.128), 0.025, 0.016, YELLOW, mass=0.004)
        _box(b, (0.0, 0.0, 0.037), (0.1074, 0.0954, 0.037), PAPER, **DECOR)
        _box(b, (0.0, 0.0, 0.025), (0.1077, 0.0957, 0.010), TEAL, **DECOR)
        mark(b, p.code, 0.021, 0.0, h + 0.0004, 0.038)
    elif p.kind == "carrier":
        # Empty corrugated beverage carrier, with two accessible compartments.
        _box(b, (0.0, 0.0, 0.003), (0.145, 0.195, 0.006), c, mass=".023")
        for s in (-1, 1):
            _box(b, (s * 0.070, 0.0, 0.018), (0.005, 0.195, 0.024), c, mass=".004")
            _box(b, (0.0, s * 0.095, 0.018), (0.135, 0.005, 0.024), c, mass=".003")
            _box(b, (s * 0.0727, 0.0, 0.018), (0.0003, 0.137, 0.014), PAPER, **DECOR)
        _box(b, (0.0, 0.0, 0.0435), (0.128, 0.032, 0.075), c, mass=".017")
        _box(b, (0.0, 0.0, 0.079), (0.128, 0.0323, 0.0045), PAPER, **DECOR)
        for s in (-1, 1):
            _box(b, (0.0, s * 0.0162, 0.061), (0.062, 0.0003, 0.013), (0.32, 0.16, 0.06), **DECOR)
    elif p.kind == "cap":
        _disk(b, (0.0, 0.0, h / 2), 0.018, h, c, mass=0.012)
        _disk(b, (0.0, 0.0, h + 0.0003), 0.015, 0.0005, (0.63, 0.65, 0.66))
        _disk(b, (0.0, 0.0, h + 0.0007), 0.010, 0.0004, c)
        for j in range(12):
            u, v = cos(j * pi / 6), sin(j * pi / 6)
            _disk(b, (0.0178 * u, 0.0178 * v, 0.014), 0.00065, 0.017, PAPER)
    elif p.kind == "tube":
        _box(b, (0.0, 0.0, h / 2), (0.151, 0.038, h), c, mass=".028")
        _box(b, (0.011, 0.0, 0.0175), (0.093, 0.0384, 0.0355), PAPER, **DECOR)
        for i in range(4):
            _box(
                b,
                (0.012, 0.011 - 0.006 * i, h + 0.0005),
                (0.058 - i * 0.009, 0.003, 0.0003),
                TEAL,
                **DECOR,
            )
    elif p.kind == "waist":
        # Flattened detergent bottle with broad shoulders and a recessed grip.
        for x, sx, sy in ((-0.056, 0.046, 0.094), (-0.009, 0.048, 0.045), (0.040, 0.050, 0.090)):
            _box(b, (x, 0.0, 0.024), (sx, sy, 0.048), c, mass=".016")
        _disk(b, (0.075, 0.0, 0.024), 0.017, 0.020, YELLOW, axis="1 0 0", mass=0.003)
        _box(b, (0.040, 0.0, 0.0483), (0.044, 0.075, 0.0004), PAPER, **DECOR)
        mark(b, p.code, 0.040, 0.0, 0.049, 0.057)
    elif p.kind in ("bottle", "flask"):
        _disk(b, (0.0, 0.0, (h - 0.021) / 2), 0.027, h - 0.021, c, mass=0.044)
        _disk(b, (0.0, 0.0, h - 0.013), 0.015, 0.016, c, mass=0.003)
        _disk(b, (0.0, 0.0, h - 0.004), 0.021, 0.008, BLUE, mass=0.004)
        _disk(b, (0.0, 0.0, 0.04), 0.0273, 0.027, PAPER)
        _disk(b, (0.0, 0.0, 0.033), 0.0276, 0.009, TEAL)
        mark(b, p.code, 0.0, 0.0, h + 0.0004, 0.038)
    elif p.kind in ("pot", "unknown"):
        _disk(b, (0.0, 0.0, h / 2), 0.031, h, c, mass=0.042)
        _disk(b, (0.0, 0.0, h - 0.002), 0.033, 0.004, ALU)
        _disk(b, (0.0, 0.0, 0.014), 0.0314, 0.008, TEAL)
        if p.code:
            mark(b, p.code, 0.0, 0.0, h + 0.0005, 0.048)
    elif p.kind in ("can", "lid"):
        _disk(b, (0.0, 0.0, h / 2), 0.029, h, c, mass=0.042)
        for z in (0.003, h - 0.003):
            _disk(b, (0.0, 0.0, z), 0.0294, 0.006, ALU)
        _disk(b, (0.0, 0.0, h + 0.0002), 0.025, 0.0004, (0.43, 0.49, 0.5))
        if p.kind == "can":
            _disk(b, (0.009, 0.0, h + 0.0006), 0.009, 0.0005, INK)
            _box(b, (-0.005, 0.0, h + 0.001), (0.022, 0.011, 0.0007), ALU, **DECOR)
            _disk(b, (0.0, 0.0, 0.052), 0.0292, 0.016, PAPER)
        else:
            _disk(b, (0.0, 0.0, h + 0.0007), 0.019, 0.0006, ALU)
    elif p.kind in ("carton", "flat"):
        _box(b, (0.0, 0.0, h / 2), (0.11, 0.062, h), c, mass=".049")
        _box(b, (0.0, 0.0, h + 0.0003), (0.11, 0.012, 0.0005), (0.79, 0.6, 0.35), **DECOR)
        _box(b, (0.016, 0.01, h + 0.0007), (0.048, 0.03, 0.0004), CERAMIC, **DECOR)
        for j in range(7):
            _box(b, (0.013, -0.001 + j * 0.0035, h + 0.001), (0.029, 0.001, 0.0002), INK, **DECOR)
        if p.kind == "flat":
            for j in range(3):
                _box(b, (0.0, -0.0312, 0.005 + j * 0.006), (0.109, 0.0003, 0.001), INK, **DECOR)
    elif p.kind == "crushed":
        # Flattened drink can. Folded middle with two distinct rolled rims.
        _box(b, (0.0, 0.0, 0.013), (0.084, 0.046, 0.026), c, mass=".031")
        for side in (-1, 1):
            _box(b, (side * 0.044, 0.0, 0.015), (0.008, 0.061, 0.030), ALU, mass=".005")
            for n in range(3):
                _box(
                    b,
                    (side * (0.011 + 0.011 * n), 0.0, 0.026),
                    (0.014, 0.046, 0.0035),
                    c if n != 1 else PAPER,
                    quat=f".987 0 {side * 0.16} 0",
                    **DECOR,
                )
        _disk(b, (0.0485, 0.0, 0.016), 0.009, 0.001, INK, axis="1 0 0")
    elif p.kind == "sleeve":
        # Long, thin and almost as wide as the jaw opening.
        _box(b, (0.0, 0.0, h / 2), (0.145, 0.071, h), c, mass=".036")
        for i, col in enumerate((TEAL, PAPER, TEAL)):
            _box(b, (0.046 - i * 0.039, 0.0, h + 0.0004), (0.036, 0.065, 0.0007), col, **DECOR)
        for i in range(5):
            _box(b, (0.009, -0.018 + 0.006 * i, h + 0.0009), (0.026, 0.002, 0.0003), INK, **DECOR)
        for s in (-1, 1):
            _box(b, (0.0, s * 0.0356, 0.008), (0.132, 0.0003, 0.009), BROWN, **DECOR)
    elif p.kind == "car":
        _box(b, (0.0, 0.0, 0.024), (0.094, 0.047, 0.03), c, mass=".066")
        _box(b, (0.009, 0.0, 0.046), (0.047, 0.042, 0.022), BLUE, mass=".012")
        for a in (-1, 1):
            for s in (-1, 1):
                _disk(b, (a * 0.031, s * 0.025, 0.014), 0.014, 0.009, INK, axis="0 1 0", mass=0.003)
    elif p.kind == "coupling":
        _disk(b, (0.0, 0.0, 0.03), 0.03, 0.089, SILVER, axis="0 1 0", mass=0.08)
        for s in (-1, 1):
            _disk(b, (0.0, s * 0.045, 0.03), 0.019, 0.002, INK, axis="0 1 0")
        for x in (-0.033, 0.033):
            _disk(b, (0.0, x, 0.03), 0.0301, 0.008, INK, axis="0 1 0")
    else:
        _box(b, (0.0, 0.0, 0.016), (0.088, 0.063, 0.032), INK, mass=".067")
        for j in range(4):
            _box(b, (-0.032 + j * 0.021, 0.0, 0.042), (0.012, 0.054, 0.02), c, mass=".002")


# Nominal patch centres in millimetres. Angles are sampled within admissible
# sectors, including opposite ends of each axis. Stack offsets are world XY.
@dataclass(frozen=True)
class Patch:
    dx: int
    y: int
    heading: int
    side: bool = False
    on: int | None = None


PATCHES = (
    Patch(81, 130, 67, True),
    Patch(-53, 183, -34),
    Patch(67, 295, 111),
    Patch(15, -10, -15, on=1),
    Patch(-67, 357, -70, True),
    Patch(37, 470, 153, True),
    Patch(-96, 605, 27),
    Patch(31, 663, 34),
    Patch(-63, 792, 29, True),
    Patch(18, 8, -11, on=7),
    Patch(70, 825, -35),
    Patch(-6, 1006, -48, True),
    Patch(-8, -3, 201, True, 14),
    Patch(-74, 1357, 18),
    Patch(63, 1235, -6),
    Patch(-58, 1570, 141),
    Patch(-85, 1132, 36),
    Patch(36, 1440, -53),
    Patch(-52, 132, -26),
    Patch(0, -54, 70, on=20),
    Patch(22, 366, 14),
    Patch(0, 54, -58, on=20),
    Patch(92, 112, 74),
    Patch(-71, 660, 29),
    Patch(25, 660, 104),
    Patch(48, 0, 0, on=23),
    Patch(11, 900, -35),
    Patch(-104, 502, 31),
    Patch(99, 768, 4),
    Patch(-82, 790, 135),
)


def scatter(w: ET.Element, seed: int) -> None:
    rng = Random(seed)
    jitter = [
        (rng.uniform(-0.005, 0.005), rng.uniform(-0.009, 0.009), rng.uniform(-10, 10))
        for _ in PATCHES
    ]
    for j, (k, p, a) in enumerate(zip(KEYS, BATCH, PATCHES, strict=True)):
        base = j if a.on is None else a.on
        dx, dy, _ = jitter[base]
        x = line.X + dx + (PATCHES[base].dx + (a.dx if a.on is not None else 0)) * 0.001
        y = dy + (PATCHES[base].y + (a.y if a.on is not None else 0)) * 0.001
        if base < 18:
            y += 1.02
        z = line.Z + 0.001
        if a.on is not None:
            z += (0.006 if BATCH[base].kind == "carrier" else BATCH[base].height) + 0.002
            if BATCH[base].kind == "carrier":
                # Rotate the contents with their compartment at initialization only.
                phi = radians(PATCHES[base].heading + jitter[base][2])
                x -= sin(phi) * a.y * 0.001
                y += (cos(phi) - 1) * a.y * 0.001
        yaw = radians(a.heading + jitter[j][2])
        if a.side:
            x -= cos(yaw) * p.height / 2
            y -= sin(yaw) * p.height / 2
            z += {"pot": 0.031, "can": 0.029, "bottle": 0.027, "flask": 0.027}[p.kind]
        b = _body(w, k, (x, y, z), yaw)
        if a.side:
            c, s = cos(yaw / 2) / sqrt(2), sin(yaw / 2) / sqrt(2)
            b.set("quat", f"{c} {-s} {c} {s}")
        furnish(b, p)
        if a.side and p.code:
            # Print the resin code on the wrapper, independently of the cap.
            local = ET.Element("wrapper")
            mark(local, p.code, p.height * 0.44, 0.0, 0.0316 if p.kind == "pot" else 0.0278, 0.042)
            for tag in local:
                u, v, h = tag.attrib["pos"].split()
                tag.set("pos", f"-{h} {v} {u}")
                tag.set("quat", ".70710678 0 -.70710678 0")
                b.append(tag)
        if a.side or p.kind == "coupling":
            # Finite rolling resistance for the compliant wrapper on rubber.
            for g in b.findall("geom[@type='cylinder']"):
                if g.get("contype") != "0" and float(g.get("mass", "0")) > 0:
                    g.set("condim", "6")
                    g.set("friction", "1 .003 .0025")


def build() -> ET.Element:
    root = compose("room")
    w = node(root, "worldbody")
    _style(root, node(root, "asset"), w, "bench")
    hall(root, 21)
    # Keep the feed path clear at the back wall.
    for geom in w.findall("geom[@type='cylinder']"):
        if geom.get("pos", "").startswith("0.74 3.105 "):
            w.remove(geom)
    node(w, "body[@name='chassis']/camera[@name='mast']").set("xyaxes", "1 -5 0 5 1 7")
    line.build(w)
    for name, (x, y, c) in BINS.items():
        bin_box(w, name, x, y, 0.224, 0.342, 0.478, 0.747, c)
    bin_box(w, CONTROL, line.X, -1.03, 0.54, 0.67, 0.19, 0.495, (0.77, 0.33, 0.08))
    scatter(w, 42)
    return root
