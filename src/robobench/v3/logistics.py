"""Mission 25. Steel picking rack opposite a stopped shipping conveyor."""

from xml.etree import ElementTree as ET

from robobench.mj.model import node
from robobench.mj.scenes import DECOR, _box, _xyz

from .factory import CERAMIC, GRAPHITE, INK, SILVER, TEAL, YELLOW

BEAM = (0.91, 0.39, 0.066)
POST = (0.055, 0.23, 0.44)


def shipping(w: ET.Element) -> None:
    node(w, "camera[@name='overview']").attrib.update(
        pos="-.38 -3.1 2.42", xyaxes=".993 -.122 0 .056 .46 .88", fovy="44"
    )
    # Walkway clearance includes the chassis as it reverses and pivots.
    for sign in (-1, 1):
        for x in (0.732, 1.395):
            _box(w, (x, 0.66 * sign, 0.95), (0.065, 0.065, 1.90), POST, name=f"upright_{x}_{sign}")
            _box(w, (x, 0.66 * sign, 0.088), (0.118, 0.118, 0.176), YELLOW)
            for i in range(20):
                _box(
                    w,
                    (x - 0.0327, 0.66 * sign, 0.232 + i * 0.084),
                    (0.001, 0.019, 0.042),
                    INK,
                    **DECOR,
                )
    for i, z in enumerate((0.223, 0.74, 1.819)):
        _box(w, (1.04, 0, z - 0.023), (0.76, 1.30, 0.046), SILVER, name=f"rack_shelf{i}")
        for x in (0.699, 1.38):
            _box(w, (x, 0, z - 0.083), (0.07, 1.258, 0.12), BEAM)
            for y in (-0.43, 0, 0.43):
                _box(w, (x - 0.0355, y, z - 0.084), (0.001, 0.18, 0.063), CERAMIC, **DECOR)
                for k in range(9):
                    _box(
                        w,
                        (x - 0.0365, y - 0.063 + 0.014 * k, z - 0.084),
                        (0.001, 0.003 + (k % 3) * 0.002, 0.049),
                        INK,
                        **DECOR,
                    )
    _box(w, (1.41, 0, 1.12), (0.018, 1.27, 1.31), GRAPHITE)
    # Reserve totes below the active stock and sealed cartons on the top shelf.
    for j in range(3):
        y = (j - 1) * 0.41
        _box(w, (1.063, y, 0.36), (0.566, 0.374, 0.274), TEAL)
        _box(w, (1.063, y, 0.49), (0.59, 0.391, 0.024), POST)
        _box(w, (0.778, y, 0.414), (0.009, 0.128, 0.045), INK)
        _box(w, (0.778, y, 0.338), (0.009, 0.159, 0.059), CERAMIC, **DECOR)
        h = 0.255 + j * 0.062
        _box(w, (1.127, y, 1.819 + h / 2), (0.46, 0.376, h), (0.70, 0.455, 0.259))
        _box(w, (1.127, y, 1.82 + h), (0.461, 0.062, 0.003), (0.92, 0.73, 0.49), **DECOR)
        _box(w, (0.896, y + 0.063, 1.935), (0.003, 0.121, 0.073), CERAMIC, **DECOR)
    # Belt at a loading stop. Rollers are on each end outside the two carton footprints.
    _box(w, (-1.04, 0, 0.686), (0.59, 1.974, 0.064), GRAPHITE)
    _box(w, (-1.04, 0, 0.729), (0.556, 0.997, 0.022), (0.08, 0.215, 0.218), name="packing_belt")
    for sign in (-1, 1):
        x = -1.04 + sign * 0.299
        _box(w, (x, 0, 0.699), (0.038, 1.98, 0.088), SILVER)
        _box(w, (x, 0, 0.687), (0.042, 1.98, 0.02), TEAL, **DECOR)
        for side in (-1, 1):
            _box(w, (x, side * 0.824, 0.348), (0.056, 0.067, 0.696), INK)
            _box(w, (x, side * 0.824, 0.033), (0.10, 0.10, 0.066), GRAPHITE)
        for i in range(8):
            ET.SubElement(
                w,
                "geom",
                type="cylinder",
                pos=_xyz((-1.04, sign * (0.53 + i * 0.06), 0.715)),
                zaxis="1 0 0",
                size=".025 .279",
                rgba=".64 .69 .71 1",
            )
    _box(w, (-1.414, 0.715, 0.705), (0.121, 0.258, 0.158), TEAL)
    _box(w, (-1.414, 0.715, 0.8), (0.109, 0.201, 0.03), INK)
    for j, color in enumerate((YELLOW, (0.75, 0.071, 0.04))):
        ET.SubElement(
            w,
            "geom",
            type="cylinder",
            size=".029 .014",
            pos=_xyz((-1.414, 0.66 + 0.11 * j, 0.824)),
            rgba=_xyz(color) + " 1",
        )
