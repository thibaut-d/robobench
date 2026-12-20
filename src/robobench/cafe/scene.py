"""Breakfast service in SI units. All manipulable bodies have a free joint."""

import math
from dataclasses import dataclass
from xml.etree import ElementTree as ET

from robobench.mj.scenes import DECOR, _box, _table, _xyz
from robobench.scenes import V
from robobench.v3.operations import _body, _disk


@dataclass(frozen=True)
class Piece:
    kind: str
    source: V
    target: V
    grip: float
    yaw: float = 0.0


TOP = 0.74
DISTRACTORS = ("extra_mug", "jar")
ITEMS: dict[str, Piece] = {}
for s, n in ((1, "1"), (-1, "2")):
    ITEMS["plate" + n] = Piece(
        "plate", (0.825, s * 0.36, TOP), (-1.04 + s * 0.094, s * 0.37, TOP), 0.028
    )
    ITEMS["saucer" + n] = Piece(
        "saucer", (0.824, s * 0.125, TOP), (-1.04 - s * 0.105, s * 0.37, TOP), 0.027
    )
    ITEMS["spoon" + n] = Piece(
        "spoon",
        (1.039, s * 0.36, TOP),
        (-1.04 - s * 0.105, s * 0.243, TOP),
        0.029,
        math.pi if s < 0 else 0.0,
    )
    ITEMS["pastry" + n] = Piece(
        "pastry",
        (1.239, s * 0.36, TOP),
        (-1.04 + s * 0.094, s * 0.37, TOP + 0.026),
        0.033,
        math.pi if s > 0 else 0.0,
    )
    ITEMS["cup" + n] = Piece(
        "cup",
        (1.04, s * 0.125, TOP),
        (-1.04 - s * 0.105, s * 0.37, TOP + 0.025),
        0.045,
        math.pi if s < 0 else 0.0,
    )
ITEMS["sugar"] = Piece("sugar", (1.239, -0.125, TOP), (-0.931, 0.0, TOP), 0.048)
ITEMS["pot"] = Piece("pot", (1.239, 0.125, TOP), (-1.15, 0.0, TOP), 0.107)
MILK = (0.96, 0.935, 0.84)
JADE = (0.06, 0.38, 0.38)
OCHRE = (0.86, 0.42, 0.105)
METAL = (0.62, 0.65, 0.7)
DARK = (0.12, 0.15, 0.16)
BRASS = (0.87, 0.56, 0.21)


def piece_shape(b: ET.Element, k: str) -> None:
    if k == "plate":
        _box(b, (0.0, 0.0, 0.013), (0.142, 0.071, 0.026), MILK, mass=".074", group="3")
    if k == "saucer":
        _disk(b, (0.0, 0.0, 0.0125), 0.037, 0.025, MILK, mass=0.062)
    if k == "cup":
        _disk(b, (0.0, 0.0, 0.031), 0.026, 0.062, JADE, mass=0.067)
        for z in (0.018, 0.049):
            _box(b, (0.036, 0.0, z), (0.025, 0.008, 0.007), JADE, mass=".001")
        _box(b, (0.048, 0.0, 0.033), (0.007, 0.008, 0.034), JADE, mass=".001")
    if k == "pastry":
        _box(b, (0.0, 0.0, 0.019), (0.092, 0.044, 0.038), OCHRE, mass=".043", group="3")
    if k == "spoon":
        _box(b, (0.011, 0.0, 0.013), (0.09, 0.019, 0.019), METAL, mass=".024", group="3")
        _box(b, (0.048, 0.0, 0.002), (0.016, 0.016, 0.004), METAL, mass=".002", group="3")
        _box(b, (-0.045, 0.0, 0.003), (0.042, 0.027, 0.006), METAL, mass=".005", group="3")
    if k == "pot":
        _disk(b, (0.0, 0.0, 0.062), 0.033, 0.124, DARK, mass=0.094)
        for side in (-1, 1):
            _box(b, (0.0, side * 0.033, 0.103), (0.024, 0.003, 0.035), DARK, mass=".003")
        for z in (0.035, 0.103):
            _box(b, (0.05, 0.0, z), (0.038, 0.012, 0.01), DARK, mass=".002")
        _box(b, (0.069, 0.0, 0.069), (0.011, 0.013, 0.078), DARK, mass=".003")
        _box(
            b, (-0.044, 0.0, 0.107), (0.035, 0.024, 0.021), METAL, mass=".004", quat=".966 0 .259 0"
        )
    if k == "sugar":
        _disk(b, (0.0, 0.0, 0.033), 0.033, 0.066, MILK, mass=0.078)


def furnish(root: ET.Element, seed: int = 42) -> None:
    from .interior import furniture

    w = root.find("worldbody")
    assert w is not None
    _table(w, 0, 1.04, 0.76, 1.24)
    _table(w, 1, -1.04, 0.76, 1.24)
    furniture(root, w)
    mug = _body(w, "extra_mug", (1.251, -0.533, TOP))
    _disk(mug, (0.0, 0.0, 0.042), 0.038, 0.084, OCHRE, mass=0.095)
    band(mug, 0.084, 0.035, DARK)
    for z in (0.018, 0.068):
        _box(mug, (0.05, 0.0, z), (0.034, 0.009, 0.009), OCHRE, mass=".003")
    _box(mug, (0.067, 0.0, 0.043), (0.009, 0.009, 0.054), OCHRE, mass=".002")
    jar = _body(w, "jar", (0.85, -0.543, TOP))
    _disk(jar, (0.0, 0.0, 0.036), 0.032, 0.072, (0.48, 0.115, 0.138), mass=0.095)
    _disk(jar, (0.0, 0.0, 0.072), 0.034, 0.012, BRASS, mass=0.003)
    band(jar, 0.038, 0.0322, MILK, 0.028)
    for name, p in ITEMS.items():
        source = p.source
        if seed == 43 and p.kind in ("cup", "spoon"):
            source = ITEMS[("cup" if p.kind == "spoon" else "spoon") + name[-1]].source
        b = _body(w, name, source, p.yaw)
        piece_shape(b, p.kind)
        porcelain(b, p.kind)


def oval(b: ET.Element, xyz: V, radii: V, color: V, angle: float = 0.0) -> None:
    ET.SubElement(
        b,
        "geom",
        DECOR,
        type="ellipsoid",
        pos=_xyz(xyz),
        size=_xyz(radii),
        rgba=_xyz(color) + " 1",
        quat=f"{math.cos(angle / 2)} 0 0 {math.sin(angle / 2)}",
    )


def band(b: ET.Element, height: float, radius: float, color: V, h: float = 0.002) -> None:
    _disk(b, (0.0, 0.0, height), radius, h, color)


def porcelain(b: ET.Element, k: str) -> None:
    if k == "plate":
        for z, h, w, c in (
            (0.012, 0.024, 0.0355, MILK),
            (0.021, 0.002, 0.036, JADE),
            (0.025, 0.002, 0.0365, BRASS),
            (0.026, 0.001, 0.033, MILK),
        ):
            _box(b, (0.0, 0.0, z), (0.094, 2 * w, h), c, **DECOR)
            for s in (-1, 1):
                _disk(b, (s * 0.047, 0.0, z), w, h, c)
    if k == "saucer":
        band(b, 0.02, 0.0375, JADE, 0.003)
        band(b, 0.025, 0.0376, BRASS)
        band(b, 0.026, 0.034, MILK, 0.0007)
    if k == "cup":
        band(b, 0.006, 0.0264, BRASS, 0.003)
        band(b, 0.062, 0.0265, BRASS)
        band(b, 0.063, 0.024, MILK, 0.001)
        band(b, 0.0636, 0.0215, (0.22, 0.084, 0.027), 0.0008)
        band(b, 0.064, 0.0194, (0.115, 0.048, 0.024), 0.0003)
        oval(b, (0.006, 0.009, 0.0644), (0.008, 0.002, 0.00015), (0.72, 0.44, 0.21), -0.55)
    if k == "pot":
        band(b, 0.056, 0.0333, (0.315, 0.17, 0.104), 0.082)
        for t in (0.014, 0.097, 0.123):
            band(b, t, 0.034, BRASS, 0.006)
        for i in range(6):
            a = math.pi * i / 3
            _box(
                b,
                (0.0328 * math.cos(a), 0.0328 * math.sin(a), 0.056),
                (0.003, 0.003, 0.085),
                DARK,
                **DECOR,
            )
        oval(b, (0.0, 0.0, 0.124), (0.034, 0.034, 0.007), DARK)
        band(b, 0.134, 0.006, BRASS, 0.011)
        band(b, 0.14, 0.012, DARK, 0.006)
    if k == "sugar":
        for t in (0.006, 0.057):
            band(b, t, 0.0334, JADE, 0.004)
        oval(b, (0.0, 0.0, 0.066), (0.033, 0.033, 0.01), MILK)
        band(b, 0.066, 0.034, BRASS, 0.002)
        oval(b, (0.0, 0.0, 0.078), (0.007, 0.007, 0.007), BRASS)
    if k == "spoon":
        oval(b, (-0.047, 0.0, 0.004), (0.022, 0.014, 0.004), METAL)
        oval(b, (-0.047, 0.0, 0.007), (0.018, 0.011, 0.001), (0.37, 0.45, 0.51))
        _box(b, (-0.021, 0.0, 0.009), (0.033, 0.006, 0.006), METAL, quat=".993 0 -.118 0", **DECOR)
        oval(b, (0.021, 0.0, 0.012), (0.041, 0.010, 0.010), (0.19, 0.28, 0.29))
        oval(b, (0.048, 0.0, 0.008), (0.014, 0.009, 0.008), (0.19, 0.28, 0.29))
        _disk(b, (-0.006, 0.0, 0.012), 0.008, 0.005, BRASS, "1 0 0")
    if k == "pastry":
        for i in range(-4, 5):
            f = i / 4
            angle = f * 0.89
            size = 1 - 0.65 * abs(f) ** 1.5
            cx = 0.051 * f
            cy = 0.009 - 0.031 * f * f
            crust = (0.89 - 0.075 * (i % 2), 0.415 - 0.068 * (i % 2), 0.097)
            oval(
                b,
                (cx, cy, 0.020 * size),
                (0.015 * size + 0.004, 0.026 * size, 0.021 * size),
                crust,
                -angle,
            )
            oval(
                b,
                (cx + 0.003 * math.cos(angle), cy - 0.003 * math.sin(angle), 0.024 * size),
                (0.010 * size, 0.024 * size, 0.019 * size),
                (0.98, 0.606, 0.202),
                -angle,
            )
            oval(
                b,
                (cx, cy, 0.025 * size),
                (0.008 * size, 0.0237 * size, 0.019 * size),
                crust,
                -angle,
            )
