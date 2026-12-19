"""MJCF furniture and independent free bodies sharing the OpenUSD layout."""

import random
from itertools import product
from xml.etree import ElementTree as ET

from robobench.scenes import CHALLENGES, COLORS, V, layout, palette

STEEL = (0.2, 0.25, 0.28)
WOOD = (0.77, 0.57, 0.37)
WALL = (0.88, 0.86, 0.81)
TRIM = (0.94, 0.94, 0.9)
DECOR = {"contype": "0", "conaffinity": "0", "mass": "0", "group": "2"}


def _xyz(p: V) -> str:
    return " ".join(map(str, p))


def _box(parent: ET.Element, pos: V, dims: V, color: V, **attrs: str) -> ET.Element:
    return ET.SubElement(
        parent,
        "geom",
        attrs,
        type="box",
        pos=_xyz(pos),
        size=" ".join(f"{v / 2:g}" for v in dims),
        rgba=_xyz(color) + " 1",
    )


def _table(
    world: ET.Element, index: int, x: float, w: float, length: float, *, bedroom: bool = False
) -> None:
    _box(world, (x, 0, 0.715), (w, length, 0.05), WOOD, name=f"table{index}")
    for leg, (a, b) in enumerate(product((-1, 1), repeat=2)):
        _box(
            world,
            (x + a * (w / 2 - 0.06), b * (length / 2 - 0.06), 0.345),
            (0.055, 0.055, 0.69),
            STEEL,
            **({"name": f"guard_table_{index}_leg_{leg}"} if bedroom else {}),
        )
    # Thin edge band below the work surface.
    _box(world, (x, 0, 0.697), (w + 0.001, length + 0.001, 0.012), (0.38, 0.26, 0.17), **DECOR)


def _room(world: ET.Element, *, bedroom: bool = False) -> None:
    # Paired tables and chairs, shelf on +Y, door on -Y, window on +X.
    for i, s in enumerate((1, -1)):
        _table(world, i, 1.65 * s, 0.8, 1.4, bedroom=bedroom)
        x, y = s * 1.72, s * 1.1
        _box(world, (x, y, 0.44), (0.44, 0.44, 0.06), (0.17, 0.43, 0.42))
        _box(world, (x, y + s * 0.20, 0.69), (0.44, 0.04, 0.44), WOOD)
        for a, b in product((-1, 1), repeat=2):
            _box(world, (x + 0.18 * a, y + 0.18 * b, 0.205), (0.04, 0.04, 0.41), STEEL)
        _box(
            world,
            (s * 0.65, 2.28, 0.93),
            (0.04, 0.4, 1.86),
            WOOD,
            **({"name": f"guard_upright_{i}"} if bedroom else {}),
        )
        trim = {"name": f"guard_skirting_{i}"} if bedroom else {}
        _box(world, (s * 2.99, 0, 0.05), (0.02, 5, 0.1), STEEL, **trim)
        _box(world, (-1.6 + s * 0.48, -2.46, 1.06), (0.045, 0.07, 2.12), TRIM)
        _box(world, (2.955, 0.25, 1.68 + s * 0.635), (0.055, 2.3, 0.04), TRIM)
    for i in range(5):
        attrs = {}
        if bedroom:
            attrs["name"] = "tea_support" if i == 1 else f"guard_shelf_{i}"
        _box(world, (0, 2.28, 0.08 + 0.44 * i), (1.26, 0.4, 0.038), WOOD, **attrs)
    _box(world, (-1.6, -2.48, 1.04), (0.92, 0.04, 2.08), WOOD)
    _box(world, (-1.28, -2.42, 1.03), (0.13, 0.08, 0.025), STEEL)
    _box(world, (-1.6, -2.46, 2.1), (1, 0.07, 0.045), TRIM)
    _box(world, (2.98, 0.25, 1.68), (0.025, 2.25, 1.25), (0.66, 0.83, 0.95), material="glazing")
    for i in range(4):
        _box(world, (2.96, -0.875 + 0.75 * i, 1.68), (0.04, 0.04, 1.3), TRIM)
    for i in range(20):
        _box(
            world,
            (0, -2.375 + 0.25 * i, 0.0001),
            (6, 0.248, 0.0002),
            (0.53 + 0.021 * (i % 3), 0.44 + 0.012 * (i % 4), 0.35),
            **DECOR,
        )


def _bedroom(world: ET.Element) -> None:
    """Fixed obstacles specific to the last challenge."""
    # Stretcher between the two inner legs. A carried bottle must clear it on exit.
    _box(world, (1.31, 0, 0.066), (0.048, 1.225, 0.052), STEEL, name="guard_rail")
    for i, x in enumerate((-0.32, 0.0)):
        _box(world, (x, 2.28, 0.74), (0.028, 0.40, 0.402), WOOD, name=f"guard_divider_{i}")
    linen = (0.93, 0.90, 0.80)
    sea = (0.12, 0.38, 0.42)
    for i, (x, y) in enumerate(product((-0.49, 1.49), (-2.38, -1.46))):
        _box(world, (x, y, 0.25), (0.085, 0.085, 0.50), WOOD, name=f"guard_post_{i}")
    _box(world, (0.5, -1.92, 0.535), (2.10, 1.04, 0.07), WOOD, name="guard_bed")
    _box(world, (1.58, -1.92, 0.575), (0.06, 1.06, 1.15), WOOD, name="guard_headboard")
    _box(world, (0.5, -1.92, 0.66), (2.05, 1, 0.18), linen, name="guard_mattress")
    _box(world, (0.24, -1.92, 0.78), (1.54, 1.02, 0.06), sea, name="duvet")
    _box(world, (1.28, -1.92, 0.815), (0.38, 0.74, 0.13), linen, name="guard_pillow")
    for x in (-0.39, -0.33, 0.84, 0.9):
        _box(world, (x, -1.92, 0.811), (0.025, 1.02, 0.002), linen, **DECOR)
    _box(world, (1.89, -2.14, 0.28), (0.48, 0.52, 0.56), WOOD, name="guard_nightstand")
    for z in (0.17, 0.42):
        _box(world, (1.89, -1.872, z), (0.43, 0.016, 0.205), linen, **DECOR)
        _box(world, (1.89, -1.855, z), (0.11, 0.018, 0.02), STEEL, **DECOR)


def _item(world: ET.Element, name: str, pos: V, color: V) -> None:
    body = ET.SubElement(world, "body", name=name, pos=_xyz(pos))
    ET.SubElement(body, "freejoint")
    if name == "bottle1":
        ET.SubElement(
            body,
            "geom",
            name=name,
            type="cylinder",
            size=".04 .095",
            pos="0 0 -.025",
            mass=".25",
            rgba=_xyz(color) + " 1",
        )
        ET.SubElement(
            body,
            "geom",
            type="cylinder",
            size=".02 .025",
            pos="0 0 .095",
            mass=".03",
            rgba=_xyz(STEEL) + " 1",
        )
        ET.SubElement(
            body,
            "geom",
            DECOR,
            type="cylinder",
            size=".0405 .022",
            pos="0 0 -.018",
            rgba=_xyz(TRIM) + " 1",
        )
    elif name == "cup1":
        ET.SubElement(
            body,
            "geom",
            name=name,
            type="cylinder",
            size=".045 .06",
            mass=".16",
            rgba=_xyz(color) + " 1",
        )
        ET.SubElement(
            body,
            "geom",
            DECOR,
            type="cylinder",
            size=".0395 .0005",
            pos="0 0 .06",
            rgba=".11 .09 .07 1",
        )
        for z in (-0.035, 0.035):
            _box(body, (0.06, 0, z), (0.05, 0.014, 0.014), color, mass=".005")
        _box(body, (0.085, 0, 0), (0.014, 0.014, 0.084), color, mass=".01")
    elif name == "box1":
        _box(body, (0, 0, 0), (0.24, 0.18, 0.16), color, name=name, mass=".4")
        _box(body, (0, 0, 0.08), (0.24, 0.03, 0.001), WOOD, **DECOR)
    else:
        _box(body, (0, 0, 0), (0.05, 0.05, 0.05), color, name=name, mass=".06")


def _style(root: ET.Element, asset: ET.Element, world: ET.Element, scene: str) -> None:
    visual = root.find("visual")
    if visual is None:
        visual = ET.SubElement(root, "visual")
    ET.SubElement(visual, "global", offwidth="640", offheight="480")
    # One sample per pixel keeps metric depth aligned with the pixel-centre ray.
    ET.SubElement(visual, "quality", offsamples="0", shadowsize="2048")
    ET.SubElement(visual, "map", znear=".001", zfar="12")
    ET.SubElement(
        visual, "headlight", ambient=".44 .44 .46", diffuse=".34 .34 .34", specular=".1 .1 .1"
    )
    ET.SubElement(
        asset,
        "texture",
        type="skybox",
        builtin="gradient",
        rgb1=".50 .65 .74",
        rgb2=".85 .87 .88",
        width="256",
        height="1536",
    )
    ET.SubElement(
        asset,
        "texture",
        name="tiles",
        type="2d",
        builtin="checker",
        rgb1=".40 .47 .51",
        rgb2=".42 .49 .53",
        mark="edge",
        markrgb=".31 .38 .41",
        width="256",
        height="256",
    )
    ET.SubElement(
        asset,
        "material",
        name="tile_floor",
        texture="tiles",
        texrepeat="1 1",
        texuniform="true",
        specular=".05",
    )
    ET.SubElement(asset, "material", name="glazing", emission=".3")
    ET.SubElement(
        world,
        "light",
        type="spot",
        pos="1 -1.5 3.75",
        dir="-.25 .4 -1",
        attenuation="1 0 0",
        cutoff="55",
        diffuse=".57 .55 .52",
        specular=".2 .2 .2",
    )
    ET.SubElement(world, "geom", name="floor", type="plane", size="0 0 .1", material="tile_floor")
    # Operator inspection only. The public catalog restricts observations to mast and wrist.
    if scene in ("room", "navigation"):
        pos, axes, fovy = "0 -2.35 2.7", "1 0 0 0 .67 .74", "78"
    elif scene == "fixed":
        pos, axes, fovy = ".82 -1.12 .96", ".848 .530 0 -.206 .330 .921", "50"
    else:
        pos, axes, fovy = "2.35 -2.3 2.2", ".8 .6 0 -.3 .4 .866", "39"
    ET.SubElement(world, "camera", name="overview", pos=pos, xyaxes=axes, fovy=fovy)


def populate(root: ET.Element, scene: str, seed: int) -> None:
    coords = layout(scene, seed)
    number = int(scene[9:]) if scene in CHALLENGES else 0
    if number:
        scene = "room" if number == 20 else "bench"
    colors = palette(seed)
    world = root.find("worldbody")
    asset = root.find("asset")
    if world is None or asset is None:
        raise ValueError("Éléments MJCF worldbody et asset requis")
    _style(root, asset, world, scene)
    if scene == "bench":
        _table(world, 0, 0.79, 0.7, 1.2)
    if scene in ("room", "navigation"):
        for s in (-1, 1):
            side = {"name": f"guard_wall_x_{s}"} if number == 20 else {}
            end = {"name": f"guard_wall_y_{s}"} if number == 20 else {}
            _box(world, (3.05 * s, 0, 1.45), (0.1, 5, 2.9), WALL, **side)
            _box(world, (0, 2.55 * s, 1.45), (6, 0.1, 2.9), (0.60, 0.74, 0.77), **end)
    if scene == "navigation":
        rng = random.Random(seed)
        for x, y in [(1.6, 0.1), (-1.3, -1), (0, 1.55), (-2, 0.9), (0.8, -1.7)]:
            _box(world, (x, y + rng.uniform(-0.2, 0.2), 0.36), (0.55, 0.55, 0.72), WOOD)
    if scene == "room":
        _room(world, bedroom=number == 20)
    if number == 20:
        _bedroom(world)
    if number:
        if number <= 17:
            from . import constrained

            constrained.furnish(world, number)
        else:
            from . import tidy

            tidy.furnish(world, number, seed)
            if number == 20:
                from . import household

                household.populate(world)
                return
        pigments = {**COLORS, "yellow": (0.95, 0.78, 0.06)}
        for name, p in coords.items():
            _item(world, name, p, pigments[name.rstrip("0123456789")])
        return
    for name, p in coords.items():
        _item(world, name, p, COLORS[colors[name]])
