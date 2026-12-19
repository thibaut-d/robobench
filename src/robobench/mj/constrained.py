"""Fixed MuJoCo challenges on the 74 cm workbench. Dimensions in metres."""

from xml.etree import ElementTree as ET

from robobench.scenes import V

from .scenes import DECOR, STEEL, WOOD, _box

TARGET = (0.76, 0.2075)
BUFFER = (0.76, -0.2075)
REST = 0.765


def positions(number: int) -> dict[str, V]:
    if number == 11:
        return {"red1": (0.522, 0.2075, REST)}
    if number == 12:
        return {"red1": (0.65, -0.18, REST), "green1": (0.52, -0.18, REST)}
    if number == 13:
        return {"red1": (0.72, -0.17, REST)}
    if number == 14:
        return {"red1": (0.78, -0.24, REST)}
    if number == 15:
        return {"red1": (0.87, -0.19, REST)}
    if number == 16:
        return {
            "red1": (0.60, -0.14, REST),
            "green1": (0.60, -0.075, REST),
            "green2": (0.60, -0.205, REST),
        }
    if number == 17:
        return {"red1": (0.56, 0.0, REST), "blue1": (0.56, 0.0, REST + 0.05)}
    raise ValueError(number)


def furnish(world: ET.Element, number: int) -> None:
    def guard(name: str, pos: V, dims: V, color: V = STEEL) -> None:
        _box(world, pos, dims, color, name=f"guard_{name}")

    _box(world, (*TARGET, 0.7401), (0.15, 0.15, 0.0002), (1, 0.81, 0.01), **DECOR)
    if number == 11:
        for side, sign in (("left", 1), ("right", -1)):
            guard(side, (0.522, 0.2075 + sign * 0.05, 0.78), (0.15, 0.014, 0.08))
    elif number == 12:
        guard("end", (0.755, -0.14, 0.84), (0.02, 0.20, 0.20))
        guard("side", (0.615, -0.24, 0.84), (0.26, 0.02, 0.20))
    elif number == 13:
        guard("top", (0.78, -0.17, 1.07), (0.33, 0.36, 0.02), WOOD)
        for side, y in (("left", -0.01), ("right", -0.33)):
            guard(side, (0.78, y, 0.90), (0.33, 0.02, 0.32))
    elif number == 14:
        guard("post", (0.60, -0.11, 0.975), (0.05, 0.05, 0.47))
    elif number == 15:
        guard("front", (0.51, -0.21, 0.894), (0.02, 0.38, 0.308))
        guard("leg", (0.51, -0.39, 1.134), (0.02, 0.02, 0.172))
        guard("back", (1.07, -0.21, 0.98), (0.02, 0.38, 0.48))
        guard("desk", (0.79, -0.21, 1.23), (0.58, 0.38, 0.02), WOOD)
    elif number == 17:
        _box(world, (*BUFFER, 0.7401), (0.15, 0.15, 0.0002), (0.55, 0.55, 0.55), **DECOR)
