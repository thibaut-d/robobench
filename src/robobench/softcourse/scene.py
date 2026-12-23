"""Replace only the working surface of the calibrated grip fixture."""

import random
from xml.etree import ElementTree as ET

from robobench.mj.model import node
from robobench.mj.scenes import DECOR, _box
from robobench.softbench.scene import COLORS, DEST, SOURCE, TOP
from robobench.softbench.scene import build as fixture
from robobench.v3.factory import CERAMIC, INK, SILVER

ROWS = {31: (0.0,), 32: (0.22, 0.0, -0.22), 33: (0.24, 0.08, -0.08, -0.24)}
TRAY = ((0.803, 0.114), (0.803, -0.114), (0.817, 0.114), (0.817, -0.114))
MODULE_HEIGHT = 0.052
PCB = (0.035, 0.49, 0.24)
GOLD = (0.99, 0.69, 0.14)
GRAPHITE = (0.085, 0.11, 0.14)


def electronics(w: ET.Element) -> None:
    """Two free modules. The foam bears on the end bridges above the ICs."""
    _box(w, (0.817, 0.0, TOP - 0.003), (0.26, 0.466, 0.006), INK)
    for side in (-1, 1):
        _box(w, (0.817 + 0.125 * side, 0.0, TOP + 0.033), (0.01, 0.466, 0.066), SILVER)
    for y in (-0.228, 0.0, 0.228):
        _box(w, (0.817, y, TOP + 0.033), (0.24, 0.01, 0.066), SILVER)

    for i, (x, y) in enumerate(TRAY[2:]):
        b = ET.SubElement(w, "body", name=f"case{i}", pos=f"{x} {y} {TOP + 0.027}")
        ET.SubElement(b, "freejoint")
        _box(
            b,
            (0.0, 0.0, -0.007),
            (0.152, 0.062, 0.038),
            GRAPHITE,
            mass=".040",
            friction="1 .003 .0001",
            solref=".005 1",
        )
        _box(
            b, (0.0, 0.0, 0.0135), (0.152, 0.060, 0.003), PCB, mass=".005", name=f"delicate_pcb{i}"
        )
        for j, dx in enumerate((-0.054, 0.026)):
            _box(
                b,
                (dx, 0.0, 0.0205),
                (0.011, 0.062, 0.011),
                SILVER,
                mass=".001",
                name=f"bridge{i}_{j}",
            )
        # A keyed socket and two integrated circuits are collision geometries.
        _box(
            b,
            (0.061, 0.0, 0.027),
            (0.024, 0.052, 0.024),
            CERAMIC,
            mass=".005",
            name=f"delicate_socket{i}",
        )
        _box(b, (0.061, 0.0, 0.0391), (0.016, 0.044, 0.0004), GRAPHITE, **DECOR)
        for j in range(8):
            _box(b, (0.061, 0.005 * j - 0.0175, 0.0394), (0.011, 0.0016, 0.0004), GOLD, **DECOR)
        for j, dx in enumerate((-0.032, 0.003)):
            _box(
                b,
                (dx, 0.0, 0.0175),
                (0.021, 0.021, 0.005),
                GRAPHITE,
                mass=".0015",
                name=f"delicate_ic{i}_{j}",
            )
            for side in (-1, 1):
                for pin in range(6):
                    a = 0.003 * pin - 0.0075
                    _box(b, (dx + a, side * 0.012, 0.0155), (0.0015, 0.003, 0.001), SILVER, **DECOR)
                    _box(b, (dx + side * 0.012, a, 0.0155), (0.003, 0.0015, 0.001), SILVER, **DECOR)
                    _box(
                        b,
                        (dx + a, side * 0.019, 0.0151),
                        (0.0006, 0.011, 0.0002),
                        (0.21, 0.76, 0.38),
                        **DECOR,
                    )
                _box(b, (dx, side * 0.023, 0.016), (0.011, 0.004, 0.002), CERAMIC, **DECOR)
        for j in range(12):
            _box(b, (-0.068, 0.0045 * j - 0.02475, 0.0152), (0.013, 0.0028, 0.0004), GOLD, **DECOR)
        for side in (-1, 1):
            _box(b, (-0.014, 0.0311 * side, -0.007), (0.034, 0.0003, 0.012), COLORS[1], **DECOR)
            for dx in (0.036, 0.043):
                _box(b, (dx, 0.013 * side, 0.0165), (0.004, 0.016, 0.003), GRAPHITE, **DECOR)


def sources(n: int) -> tuple[tuple[float, float], ...]:
    return TRAY if n == 33 else tuple((SOURCE, y) for y in ROWS[n])


def stiffness(n: int, seed: int) -> list[int]:
    if n == 32:
        values = [2800, 6000, 28000]
        random.Random(seed).shuffle(values)
        return values
    return [2800] if n == 31 else [6000, 2800]


def build(n: int, seed: int) -> str:
    root = ET.fromstring(fixture())
    w = node(root, "worldbody")
    blocks = w.findall("flexcomp")
    for child in list(w)[list(w).index(node(w, "geom[@name='seat0']")) :]:
        w.remove(child)
    for i, y in enumerate(ROWS[n]):
        c = COLORS[1] if n == 33 and i >= 2 else COLORS[0] if n == 33 else COLORS[2]
        if n != 33:
            _box(w, (SOURCE, y, TOP - 0.003), (0.19, 0.15, 0.006), INK, name=f"start{i}")
        _box(w, (DEST, y, TOP - 0.003), (0.19, 0.15, 0.006), INK, name=f"seat{i}")
        for side in (-1, 1):
            _box(w, (DEST + 0.088 * side, y, TOP + 0.0002), (0.01, 0.146, 0.0004), c, **DECOR)
            _box(w, (DEST, y + 0.067 * side, TOP + 0.0002), (0.174, 0.009, 0.0004), c, **DECOR)
        bars = i + 1 if n == 32 else 1
        for j in range(bars):
            _box(
                w,
                (DEST + 0.029 * (j - (bars - 1) / 2), y, TOP + 0.0002),
                (0.011, 0.078, 0.0004),
                c,
                **DECOR,
            )
    if n == 31:
        _box(w, (0.685, 0.0, TOP + 0.039), (0.022, 0.52, 0.09), SILVER)
        _box(w, (0.685, 0.0, TOP + 0.086), (0.023, 0.52, 0.004), COLORS[2])
    if n == 33:
        electronics(w)
    for i, k in enumerate(stiffness(n, seed)):
        obj = blocks[i]
        x, y = sources(n)[i]
        z = TOP + 0.027 + (MODULE_HEIGHT if n == 33 else 0.0)
        obj.set("pos", f"{x} {y} {z}")
        obj.set("rgba", " ".join(map(str, COLORS[{31: 3, 32: 4, 33: 0}[n]])) + " 1")
        node(obj, "elasticity").set("young", str(k))
        w.append(obj)
    return ET.tostring(root, encoding="unicode")
