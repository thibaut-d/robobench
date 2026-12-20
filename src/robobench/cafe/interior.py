"""Furnished dining room, with generated wood and woven linen textures."""

import math
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from robobench.mj.scenes import DECOR, _box
from robobench.v3.operations import _disk

from .scene import BRASS, JADE, MILK, oval

OAK = (0.65, 0.405, 0.223)
WALNUT = (0.36, 0.196, 0.12)
MOSS = (0.105, 0.274, 0.251)
LINEN = (0.905, 0.817, 0.657)
CLAY = (0.78, 0.327, 0.17)
WHITE = (1.0, 1.0, 1.0)


def texture(m: mj.MjModel) -> None:
    rng = np.random.default_rng(42)
    for name in ("walnut", "cloth"):
        i = m.texture(name).id
        n = 512
        y, x = np.mgrid[0:n, 0:n] / n * math.tau
        if name == "walnut":
            a = x + 0.026 * np.sin(2 * y + np.sin(5 * x)) + 0.015 * np.cos(5 * y + 7 * x)
            color = (
                222
                + 12 * np.sin(21 * a)
                + 7 * np.cos(88 * a)
                + 6 * np.sin(7 * a)
                + rng.normal(0, 4, x.shape)
            )
        else:
            color = 232 + 10 * np.cos(x * 128) + 10 * np.sin(y * 128) + rng.normal(0, 7, x.shape)
        start = m.tex_adr[i]
        m.tex_data[start : start + n * n * 3] = np.repeat(color.clip(0, 255).astype("uint8"), 3)


def plant(w: ET.Element, x: float, y: float, z: float, s: float) -> None:
    _disk(w, (x, y, z + 0.065 * s), 0.085 * s, 0.13 * s, CLAY, mass=0.25)
    _disk(w, (x, y, z + 0.12 * s), 0.094 * s, 0.022 * s, (0.97, 0.65, 0.42))
    _disk(w, (x, y, z + 0.132 * s), 0.08 * s, 0.005 * s, WALNUT)
    for i in range(13):
        a = i * 2.4
        size = 0.08 + 0.054 * (i % 4)
        h = 0.21 + i * 0.017
        c = (0.115 + 0.025 * (i % 3), 0.31 + 0.054 * (i % 4), 0.178)
        xx, yy = x + s * size * 0.6 * math.cos(a), y + s * size * 0.6 * math.sin(a)
        _disk(
            w,
            (x + (xx - x) / 2, y + (yy - y) / 2, z + s * (h + 0.12) / 2),
            0.004 * s,
            math.dist((x, y, 0.12 * s), (xx, yy, h * s)),
            c,
            f"{xx - x} {yy - y} {(h - 0.12) * s}",
        )
        oval(w, (xx, yy, z + h * s), (0.55 * s * size, 0.043 * s, 0.014 * s), c, a)


def furniture(root: ET.Element, w: ET.Element) -> None:
    asset = root.find("asset")
    assert asset is not None
    for name in ("walnut", "cloth"):
        ET.SubElement(
            asset, "texture", name=name, type="2d", builtin="flat", width="512", height="512"
        )
        ET.SubElement(
            asset,
            "material",
            name=name,
            texture=name,
            specular=".13",
            texuniform="true",
            texrepeat="1.25 1.25",
        )
    for g in w.findall("geom"):
        if g.get("name") in ("table0", "table1"):
            g.set("material", "walnut")
            g.set("rgba", ".80 .56 .354 1")
    for i in range(27):
        yy = (i - 13) * 0.195
        _box(
            w,
            (0.0, yy, 0.0001),
            (6.1, 0.194, 0.0002),
            (0.76 - 0.03 * (i % 4), 0.575 - 0.026 * (i % 4), 0.405 - 0.02 * (i % 4)),
            material="walnut",
            **DECOR,
        )
        for j in (-1, 0, 1):
            _box(
                w,
                (j * 2 + (i % 3 - 1) * 0.52, yy, 0.00029),
                (0.002, 0.194, 0.0001),
                WALNUT,
                **DECOR,
            )
    for s in (-1, 1):
        for x, y, width, d in [(s * 3.0, 0.0, 0.08, 5.1), (0.0, s * 2.52, 6.0, 0.08)]:
            _box(w, (x, y, 1.65), (width, d, 3.3), (0.964, 0.911, 0.799))
            _box(w, (x, y, 0.425), (width + 0.024, d + 0.024, 0.85), (0.36, 0.508, 0.47), **DECOR)
            _box(w, (x, y, 0.856), (width + 0.058, d + 0.058, 0.035), MOSS, **DECOR)
            _box(w, (x, y, 0.049), (width + 0.059, d + 0.059, 0.098), MILK, **DECOR)
        # Upholstered chairs with a bentwood top rail.
        yy = s * 0.817
        for sign in (-1, 1):
            for side in (-1, 1):
                _box(
                    w,
                    (-1.04 + side * 0.183, yy + sign * 0.168, 0.211),
                    (0.038, 0.038, 0.422),
                    WALNUT,
                )
            _box(w, (-1.04 + sign * 0.18, yy + s * 0.187, 0.655), (0.039, 0.038, 0.527), WALNUT)
        _box(w, (-1.04, yy, 0.426), (0.446, 0.411, 0.043), WALNUT)
        _box(w, (-1.04, yy, 0.47), (0.437, 0.407, 0.056), MOSS, material="cloth")
        _box(w, (-1.04, yy + s * 0.184, 0.84), (0.41, 0.049, 0.153), OAK, material="walnut")
        _box(
            w, (-1.04, yy + s * 0.151, 0.84), (0.341, 0.024, 0.10), MOSS, material="cloth", **DECOR
        )
        # Woven mats with a striped selvedge and folded napkin.
        _box(
            w, (-1.04, 0.365 * s, 0.74015), (0.545, 0.335, 0.0003), LINEN, material="cloth", **DECOR
        )
        for side in (-1, 1):
            for offset, width in ((0.244, 0.009), (0.254, 0.002), (0.236, 0.003)):
                _box(
                    w,
                    (-1.04 + offset * side, 0.365 * s, 0.74034),
                    (width, 0.335, 0.00008),
                    MOSS,
                    **DECOR,
                )
        _box(
            w, (-1.04 + 0.102 * s, 0.244 * s, 0.744), (0.148, 0.057, 0.007), JADE, material="cloth"
        )
        _box(w, (-1.04 + 0.102 * s, 0.244 * s, 0.748), (0.026, 0.06, 0.009), BRASS)
        for a in range(4):
            _box(
                w,
                (-1.04 + s * 0.104 + 0.006 * a, 0.245 * s, 0.753),
                (0.002, 0.052, 0.001),
                WALNUT,
                **DECOR,
            )
    # Buffet with recessed drawer fronts and brass pulls.
    _box(w, (1.075, 0.0, 0.39), (0.652, 1.18, 0.629), MOSS)
    for i in (-1, 0, 1):
        for j in (-1, 1):
            _box(
                w,
                (0.738, 0.388 * i, 0.384 + j * 0.151),
                (0.022, 0.372, 0.289),
                (0.185, 0.375, 0.348),
            )
            _box(w, (0.723, 0.388 * i, 0.384 + j * 0.151), (0.012, 0.311, 0.218), MOSS, **DECOR)
            _box(w, (0.703, 0.388 * i, 0.424 + j * 0.151), (0.025, 0.109, 0.016), BRASS)
    plant(w, 1.292, 0.532, 0.74, 0.58)
    plant(w, -2.46, 1.83, 0.0, 1.95)
    plant(w, 2.38, -1.85, 0.0, 1.68)
    # A window with muntins and linen curtains on the far wall.
    for sign in (-1, 1):
        _box(
            w,
            (-0.45, sign * 2.435, 1.70),
            (2.12, 0.032, 1.455),
            (0.55, 0.831, 0.928),
            material="glazing",
        )
        for i in range(-2, 3):
            _box(w, (-0.45 + 0.53 * i, sign * 2.40, 1.70), (0.044, 0.075, 1.51), MILK)
        for j in (-1, 0, 1):
            _box(w, (-0.45, sign * 2.399, 1.70 + 0.735 * j), (2.18, 0.077, 0.046), MILK)
        _box(w, (-0.45, sign * 2.36, 0.956), (2.44, 0.197, 0.064), OAK)
        for side in (-1, 1):
            for j in range(5):
                _disk(w, (-0.45 + side * (1.07 + j * 0.060), sign * 2.32, 1.38), 0.047, 2.36, LINEN)
        # Paired framed prints, one over each piece of furniture.
        for side in (-1, 1):
            cy = 0.37 * side
            _box(w, (sign * 2.912, cy, 1.62), (0.048, 0.604, 0.81), WALNUT)
            _box(w, (sign * 2.878, cy, 1.62), (0.022, 0.556, 0.755), MILK, **DECOR)
            _disk(w, (sign * 2.864, cy, 1.746), 0.154, 0.004, CLAY if side > 0 else JADE, "1 0 0")
            for j in range(4):
                _box(
                    w,
                    (sign * 2.855, cy, 1.571 - 0.061 * j),
                    (0.012, 0.301 - 0.032 * j, 0.027),
                    MOSS if side > 0 else CLAY,
                    **DECOR,
                )
    plant(w, -1.18, 2.31, 0.989, 0.65)
    plant(w, 0.196, -2.31, 0.989, 0.54)
