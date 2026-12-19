"""USD procedural fixtures. Only the simulator and offline tests import this module."""

import random
from pathlib import Path
from typing import Any

type V = tuple[float, float, float]
WOOD = (0.47, 0.26, 0.11)
STEEL = (0.15, 0.18, 0.20)
PAINT = (0.76, 0.74, 0.68)
COLORS = {"red": (0.84, 0.018, 0.01), "green": (0.028, 0.48, 0.08), "blue": (0.017, 0.14, 0.8)}
SCENES = ("fixed", "bench", "navigation", "room")
CHALLENGES = tuple(f"challenge{i}" for i in range(11, 21))


def palette(seed: int) -> dict[str, str]:
    """Keep the cubes identifiable, vary the count of other red objects."""
    rng = random.Random(seed)
    colors = {c + "1": c for c in COLORS}
    for item in ("box1", "cup1", "bottle1"):
        colors[item] = rng.choice(tuple(COLORS))
    return colors


def layout(scene: str, seed: int) -> dict[str, V]:
    if scene in CHALLENGES:
        n = int(scene[9:])
        if n <= 17:
            from .mj import constrained

            return constrained.positions(n)
        from .mj import tidy

        return tidy.positions(n)
    rng = random.Random(seed)
    if scene not in SCENES:
        raise ValueError(scene)
    if scene == "fixed":
        return {"red1": (0.50, 0, 0.025)}
    if scene == "navigation":
        return {}
    bench = scene == "bench"
    x = 0.55 if bench else 1.45
    result: dict[str, V] = {}
    slots = [0, 0.23, -0.23]
    if bench:
        rng.shuffle(slots)
    for color, y in zip(COLORS, slots, strict=True):
        result[color + "1"] = (x + rng.uniform(-0.03, 0.03), y + rng.uniform(-0.05, 0.05), 0.765)
    if not bench:
        result.update(box1=(-1.61, 0.38, 0.82), bottle1=(-1.46, 0, 0.86), cup1=(-1.52, -0.35, 0.8))
    return result


def build(stage: Any, scene: str, seed: int) -> dict[str, str]:
    from pxr import Gf, UsdGeom, UsdLux, UsdPhysics

    if scene in CHALLENGES:
        raise ValueError("Scène disponible sous MuJoCo uniquement")
    coords = layout(scene, seed)
    colors = palette(seed)
    root = "/World/Playground"
    UsdGeom.Xform.Define(stage, root)

    def shape(
        path: str, p: V, d: V, color: V, cylinder: bool = False, collide: bool = True
    ) -> None:
        if cylinder:
            geom = UsdGeom.Cylinder.Define(stage, path)
            geom.CreateHeightAttr(d[2])
            geom.CreateRadiusAttr(d[0] / 2)
        else:
            geom = UsdGeom.Cube.Define(stage, path)
            geom.CreateSizeAttr(1.0)
        geom.AddTranslateOp().Set(Gf.Vec3d(*p))
        if not cylinder:
            geom.AddScaleOp().Set(Gf.Vec3f(*d))
        geom.CreateDisplayColorAttr([Gf.Vec3f(*color)])
        if collide:
            UsdPhysics.CollisionAPI.Apply(geom.GetPrim())

    def box(name: str, p: V, d: V, color: V) -> None:
        shape(root + "/" + name, p, d, color)

    def table(name: str, x: float, w: float, length: float) -> None:
        box(name, (x, 0, 0.715), (w, length, 0.05), WOOD)
        for i, (dx, dy) in enumerate([(a, b) for a in (-1, 1) for b in (-1, 1)]):
            box(
                f"{name}_leg{i}",
                (x + dx * (w / 2 - 0.06), dy * (length / 2 - 0.06), 0.345),
                (0.055, 0.055, 0.69),
                STEEL,
            )

    UsdLux.DomeLight.Define(stage, root + "/Sky").CreateIntensityAttr(320.0)
    if scene == "bench":
        table("Workbench", 0.79, 0.7, 1.2)
    if scene in ("room", "navigation"):
        for i, s in enumerate((-1, 1)):
            box(f"Side{i}", (3.05 * s, 0, 1.45), (0.1, 5, 2.9), PAINT)
            box(f"Wall{i}", (0, 2.55 * s, 1.45), (6, 0.1, 2.9), (0.46, 0.59, 0.63))
        for i in range(2):
            lamp = UsdLux.RectLight.Define(stage, root + f"/Lamp{i}")
            lamp.AddTranslateOp().Set((i * 3 - 1.5, 0, 2.84))
            lamp.CreateIntensityAttr(1200.0)
            lamp.CreateWidthAttr(1.2)
            lamp.CreateHeightAttr(0.45)
    if scene == "navigation":
        rng = random.Random(seed)
        for i, (x, y) in enumerate([(1.6, 0.1), (-1.3, -1), (0, 1.55), (-2, 0.9), (0.8, -1.7)]):
            box(f"Barrier{i}", (x, y + rng.uniform(-0.2, 0.2), 0.36), (0.55, 0.55, 0.72), WOOD)
    if scene == "room":
        box("Door", (-1.6, -2.48, 1.04), (0.92, 0.04, 2.08), WOOD)
        box("Latch", (-1.28, -2.42, 1.03), (0.13, 0.08, 0.025), STEEL)
        for i, s in enumerate((-1, 1)):
            box(f"Skirting{i}", (2.99 * s, 0, 0.05), (0.02, 5, 0.1), STEEL)
            box(f"Frame{i}", (-1.6 + 0.48 * s, -2.46, 1.06), (0.045, 0.07, 2.12), PAINT)
        box("Lintel", (-1.6, -2.46, 2.1), (1, 0.07, 0.045), PAINT)
        box("Window", (2.98, 0.25, 1.68), (0.025, 2.25, 1.25), (0.58, 0.8, 0.93))
        for i in range(4):
            box(f"Mullion{i}", (2.96, -0.875 + 0.75 * i, 1.68), (0.04, 0.04, 1.3), PAINT)
        for i, s in enumerate((-1, 1)):
            box(f"Trim{i}", (2.955, 0.25, 1.68 + 0.635 * s), (0.055, 2.3, 0.04), PAINT)
        for i, s in enumerate((-1, 1)):
            table(f"Table{i}", 1.65 * s, 0.8, 1.4)
            x, y = s * 1.72, s * 1.1
            box(f"Seat{i}", (x, y, 0.44), (0.44, 0.44, 0.06), (0.18, 0.32, 0.28))
            box(f"Back{i}", (x, y + s * 0.20, 0.69), (0.44, 0.04, 0.44), WOOD)
            for k, (a, b) in enumerate([(-1, 1), (-1, -1), (1, 1), (1, -1)]):
                box(
                    f"Chair{i}_leg{k}",
                    (x + 0.18 * a, y + 0.18 * b, 0.205),
                    (0.04, 0.04, 0.41),
                    STEEL,
                )
            box(f"Panel{i}", (0.65 * s, 2.28, 0.93), (0.04, 0.40, 1.86), WOOD)
        for i in range(5):
            box(f"Shelf{i}", (0, 2.28, 0.08 + 0.44 * i), (1.26, 0.40, 0.038), WOOD)
        for i in range(20):
            shape(
                root + f"/Floor{i}",
                (0, -2.375 + 0.25 * i, 0.0001),
                (6, 0.248, 0.0002),
                (0.32 + 0.018 * (i % 3), 0.25, 0.18),
                collide=False,
            )
    paths = {}
    for name, p in coords.items():
        color = COLORS[colors[name]]
        path = paths[name] = root + "/" + name
        body = UsdGeom.Xform.Define(stage, path)
        body.AddTranslateOp().Set(Gf.Vec3d(*p))
        if name == "bottle1":
            shape(path + "/Body", (0, 0, -0.025), (0.08, 0.08, 0.19), color, True)
            shape(path + "/Label", (0, 0, -0.018), (0.081, 0.081, 0.044), PAINT, True, False)
            shape(path + "/Neck", (0, 0, 0.095), (0.04, 0.04, 0.05), STEEL, True)
            mass = 0.28
        elif name == "cup1":
            shape(path + "/Body", (0, 0, 0), (0.09, 0.09, 0.12), color, True)
            shape(
                path + "/Inside",
                (0, 0, 0.06),
                (0.079, 0.079, 0.001),
                (0.05, 0.04, 0.03),
                True,
                False,
            )
            for i, z in enumerate((-0.035, 0.035)):
                shape(path + f"/Rim{i}", (0.06, 0, z), (0.05, 0.014, 0.014), color)
            shape(path + "/Handle", (0.085, 0, 0), (0.014, 0.014, 0.084), color)
            mass = 0.18
        elif name == "box1":
            shape(path + "/Box", (0, 0, 0), (0.24, 0.18, 0.16), color)
            shape(path + "/Tape", (0, 0, 0.08), (0.24, 0.03, 0.001), WOOD, collide=False)
            mass = 0.4
        else:
            shape(path + "/Cube", (0, 0, 0), (0.05, 0.05, 0.05), COLORS[name[:-1]])
            mass = 0.06
        UsdPhysics.RigidBodyAPI.Apply(body.GetPrim())
        UsdPhysics.MassAPI.Apply(body.GetPrim()).CreateMassAttr(mass)
    return paths


def export_usd(path: Path, scene: str, seed: int) -> None:
    """Portable scene inspection without Kit, proprietary assets or a dynamics runtime."""
    from pxr import Usd, UsdGeom, UsdPhysics

    if path.exists() or path.suffix not in (".usda", ".usdc"):
        raise ValueError("Choisir un nouveau fichier .usda ou .usdc")
    stage = Usd.Stage.CreateInMemory()
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    stage.SetDefaultPrim(UsdGeom.Xform.Define(stage, "/World").GetPrim())
    floor = UsdGeom.Cube.Define(stage, "/World/Ground")
    floor.CreateSizeAttr(1.0)
    floor.AddTranslateOp().Set((0, 0, -0.05))
    floor.AddScaleOp().Set((6, 5, 0.1))
    UsdPhysics.CollisionAPI.Apply(floor.GetPrim())
    build(stage, scene, seed)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not stage.GetRootLayer().Export(str(path.resolve())):
        raise OSError("Export USD impossible")
