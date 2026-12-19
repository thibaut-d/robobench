"""Open-field rows, rooted vines and soil materials shared by agricultural tasks."""

import math
import random
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from robobench.mj.model import node
from robobench.mj.scenes import DECOR, _box, _xyz
from robobench.scenes import V

BED = 0.085
POT_Z = BED + 0.025
WOOD = (0.53, 0.357, 0.182)
DRIP = (0.092, 0.096, 0.073)
GREENS = ((0.18, 0.38, 0.07), (0.39, 0.59, 0.09), (0.22, 0.47, 0.105), (0.115, 0.30, 0.052))
EARTH = (0.45, 0.285, 0.155)


def branch(w: ET.Element, a: V, b: V, radius: float, color: V, name: str = "") -> None:
    ET.SubElement(
        w,
        "geom",
        {} if name else DECOR,
        type="capsule",
        fromto=f"{_xyz(a)} {_xyz(b)}",
        size=str(radius),
        rgba=_xyz(color) + " 1",
        name=name,
    )


def leaves(w: ET.Element, base: V, length: float, phase: float, count: int = 5) -> None:
    x, y, z = base
    for i in range(count):
        angle = i * 2.4 + phase
        s = length * (1.0 - 0.25 * (i % 3) / 2)
        rise = 0.15 + 0.22 * (i % 4)
        d = math.cos(rise)
        ax = (math.cos(angle) * d, math.sin(angle) * d, math.sin(rise))
        mid = (x + ax[0] * s * 0.48, y + ax[1] * s * 0.48, z + ax[2] * s * 0.48)
        ET.SubElement(
            w,
            "geom",
            DECOR,
            type="ellipsoid",
            pos=_xyz(mid),
            size=_xyz((s * 0.53, s * 0.23, s * 0.062)),
            xyaxes=_xyz(ax) + f" {-math.sin(angle)} {math.cos(angle)} 0",
            rgba=_xyz(GREENS[i % 4]) + " 1",
        )


def _rows(w: ET.Element, harvest: bool) -> None:
    rng = random.Random(137)
    for side in (-1, 1):
        for row in range(3):
            x = side * (0.86 + 1.40 * row)
            # Raised soil with slope shoulders. The centre aisle remains wheel-clear.
            _box(
                w,
                (x, 0, BED / 2),
                (0.80, 11, BED),
                (1.0, 1.0, 1.0),
                material="loam",
                name=f"bed_{side}_{row}",
            )
            for sign in (-1, 1):
                _box(
                    w,
                    (x + 0.454 * sign, 0, 0.033),
                    (0.144, 11, 0.020),
                    (1.0, 1.0, 1.0),
                    material="loam",
                    quat=f".95372 0 {sign * 0.3007} 0",
                    **DECOR,
                )
            ix = x + side * 0.325
            branch(
                w,
                (ix, -5.45, BED + 0.008),
                (ix, 5.45, BED + 0.008),
                0.009,
                DRIP,
                f"irrigation_{side}_{row}",
            )
            for emitter in range(-5, 6):
                _box(
                    w,
                    (ix, emitter, BED + 0.008),
                    (0.024, 0.043, 0.024),
                    (0.20, 0.25, 0.23),
                    **DECOR,
                )
            if harvest:
                for j, y in enumerate((-5.1, -2.5, -0.69, 0.69, 2.5, 5.1)):
                    _box(
                        w,
                        (x + 0.125, y, 0.699),
                        (0.043, 0.043, 1.398),
                        WOOD,
                        name=f"post_{side}_{row}_{j}",
                    )
                for h in (0.48, 0.82, 1.17):
                    branch(w, (x + 0.124, -5.1, h), (x + 0.124, 5.1, h), 0.003, DRIP)
            for i in range(-12, 13):
                if side == 1 and row == 0 and abs(i) < 2:
                    continue
                y = i * 0.405 + rng.uniform(-0.048, 0.048)
                if harvest:
                    h = rng.uniform(0.85, 1.14)
                    branch(
                        w,
                        (x, y, BED),
                        (x + 0.041, y, h),
                        0.014,
                        GREENS[0],
                        f"stock_{side}_{row}_{i}",
                    )
                    for j in range(4):
                        height = h * (0.33 + 0.20 * j) + rng.uniform(-0.041, 0.041)
                        bend = 0.041 * (height - BED) / (h - BED)
                        leaves(
                            w,
                            (x + bend, y, height),
                            rng.uniform(0.154, 0.228),
                            rng.random() * 6.0,
                            5,
                        )
                else:
                    for sign in (-1, 1):
                        px = x + sign * 0.15
                        py = y + sign * 0.076
                        # Solid centre of each neighbouring plant, decorative leaf tips.
                        ET.SubElement(
                            w,
                            "geom",
                            type="ellipsoid",
                            size=".065 .06 .056",
                            pos=_xyz((px, py, BED + 0.04)),
                            rgba=".14 .32 .06 1",
                        )
                        leaves(w, (px, py, BED + 0.046), 0.143, rng.random() * 6.0, 5)
    # Distant hedgerow and individual trees, outside the working rows.
    for side in (-1, 1):
        for i in range(-7, 8):
            x = side * rng.uniform(8.7, 10.3)
            z = rng.uniform(1.0, 1.75)
            y = i * 1.1
            _box(w, (x, y, z / 2), (0.18, 0.18, z), WOOD, **DECOR)
            ET.SubElement(
                w,
                "geom",
                DECOR,
                type="ellipsoid",
                pos=_xyz((x, y, z)),
                size=_xyz((1.05, 1.07, rng.uniform(1.0, 1.54))),
                rgba=_xyz(rng.choice(GREENS)) + " 1",
            )
        for i in range(-7, 8):
            ET.SubElement(
                w,
                "geom",
                DECOR,
                type="ellipsoid",
                pos=f"{i} {side * 7.5} .36",
                size=f"1.2 .88 {rng.uniform(0.52, 1.2)}",
                rgba=_xyz(rng.choice(GREENS)) + " 1",
            )


def field(root: ET.Element, number: int) -> None:
    asset = node(root, "asset")
    w = node(root, "worldbody")
    sky = node(asset, "texture[@type='skybox']")
    sky.attrib.update(rgb1=".26 .55 .81", rgb2=".82 .91 .97")
    node(asset, "material[@name='tile_floor']").attrib.update(texrepeat="0.7 0.7", specular="0")
    ET.SubElement(
        asset, "texture", name="dirt", builtin="flat", type="2d", width="256", height="256"
    )
    ET.SubElement(
        asset,
        "material",
        name="loam",
        texture="dirt",
        texuniform="true",
        texrepeat="1.2 1.2",
        specular="0",
    )
    node(w, "light").attrib.update(type="directional", dir=".36 .42 -1", diffuse=".78 .77 .64")
    node(root, "visual/headlight").attrib.update(ambient=".47 .48 .51", diffuse=".19 .19 .17")
    ET.SubElement(root, "statistic", center=".35 0 .45", extent="4")
    cam = node(w, "camera[@name='overview']")
    if number == 27:
        cam.attrib.update(pos="-.48 -2.03 1.90", xyaxes=".918 -.40 0 .19 .44 .875", fovy="46")
    else:
        cam.attrib.update(pos="1.44 2.01 1.98", xyaxes="-.90 .43 0 -.235 -.495 .83", fovy="45")
    if number == 20:
        node(w, "body[@name='chassis']/camera[@name='mast']").set("xyaxes", "1 -5 0 5 1 4.5")
    _rows(w, number == 27)


def soil_materials(model: mj.MjModel) -> None:
    """Assign repeatable multi-scale albedo to the two terrain textures before rendering."""
    rng = np.random.default_rng(8149)
    for name, color in (("tiles", (166, 136, 97)), ("dirt", (110, 76, 45))):
        index = model.texture(name).id
        offset = int(model.tex_adr[index])
        data = model.tex_data[offset : offset + 256 * 256 * 3].reshape(256, 256, 3)
        variation = np.zeros((256, 256))
        for size, strength in ((1, 17), (2, 9), (8, 6), (32, 4)):
            grid = rng.normal(0, strength, (256 // size, 256 // size))
            variation += grid.repeat(size, axis=0).repeat(size, axis=1)
        data[:] = np.clip(variation[:, :, None] + color, 0, 255).astype(np.uint8)
