"""Fixed pick-and-sort fixtures. Labels are physical scene graphics, never tool text."""

from itertools import groupby
from xml.etree import ElementTree as ET

from robobench.scenes import V

from .scenes import DECOR, WOOD, _box

# Interior clearance measured from the inner faces of the four walls.
HALF_X, HALF_Y = 0.112, 0.103
BOTTOM, TOP = 0.748, 0.818
_WALL = 0.008
_SHELL = (0.32, 0.42, 0.48)
_WORDS = {"red": "ROUGE", "blue": "BLEU", "green": "VERT", "yellow": "JAUNE"}
_GLYPHS = {
    # Seven rows of five bits. Use generic blocks without font or texture dependencies.
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "G": (14, 17, 16, 23, 17, 17, 14),
    "J": (31, 2, 2, 2, 2, 18, 12),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "N": (17, 25, 25, 21, 19, 19, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 10, 4),
}


def positions(number: int) -> dict[str, V]:
    if number == 18:
        return {"red1": (0.56, 0.0, 0.765)}
    if number == 19:
        return {
            "red1": (0.565, 0.16, 0.765),
            "blue1": (0.565, 0.16, 0.815),
            "green1": (0.58, -0.22, 0.765),
        }
    if number == 20:
        return {
            "red1": (1.39, 0.085, 0.765),
            "blue1": (1.39, 0.085, 0.815),
            "blue2": (1.44, -0.29, 0.765),
            "red2": (1.40, 0.42, 0.765),
            "green1": (-1.42, 0.20, 0.765),
            "yellow1": (-1.42, 0.20, 0.815),
            "green2": (-1.38, -0.07, 0.765),
            "yellow2": (-1.43, -0.36, 0.765),
        }
    raise ValueError(number)


def _bins(number: int, seed: int) -> dict[str, tuple[float, float]]:
    # The second version permutes only the writing on each table's receptacles.
    if number == 18:
        centers = [(0.86, 0.21), (0.86, -0.21)]
        colors = ["blue", "red"]
    elif number == 19:
        centers = [(0.86, 0.325), (0.86, 0.0), (0.86, -0.325)]
        colors = ["green", "red", "blue"]
    elif number == 20:
        centers = [(1.665, 0.25), (1.665, -0.25), (-1.665, -0.25), (-1.665, 0.25)]
        colors = ["blue", "red", "yellow", "green"]
    else:
        raise ValueError(number)
    if seed % 2:
        colors = colors[1:] + colors[:1] if number == 19 else [*colors[1::-1], *colors[3:1:-1]]
    return dict(zip(colors, centers, strict=True))


def destinations(number: int, seed: int) -> dict[str, tuple[float, float]]:
    bins = _bins(number, seed)
    return {name: bins[name[:-1]] for name in positions(number)}


def _label(world: ET.Element, x: float, y: float, word: str) -> None:
    # Normal faces the mobile base. Reverse the horizontal direction on the far table.
    side = 1 if x > 0 else -1
    front = x - side * (HALF_X + _WALL)
    z = (BOTTOM + TOP) / 2
    _box(world, (front - side * 0.0005, y, z), (0.001, 0.202, 0.068), (1, 1, 1), **DECOR)
    for i, letter in enumerate(word):
        for row, bits in enumerate(_GLYPHS[letter]):
            col = 0
            for value, segment in groupby(f"{bits:05b}"):
                length = len(list(segment))
                if value == "1":
                    offset = (6 * len(word) - 1) / 2 - (6 * i + col + length / 2)
                    _box(
                        world,
                        (front - side * 0.0015, y + side * offset * 0.0065, z + (3 - row) * 0.008),
                        (0.001, length * 0.0065, 0.008),
                        (0.01, 0.01, 0.01),
                        **DECOR,
                    )
                col += length


def furnish(world: ET.Element, number: int, seed: int) -> None:
    for i, (color, (x, y)) in enumerate(_bins(number, seed).items()):
        width = 2 * (HALF_X + _WALL)
        length = 2 * (HALF_Y + _WALL)
        z = (BOTTOM + TOP) / 2
        h = TOP - BOTTOM
        _box(world, (x, y, BOTTOM - _WALL / 2), (width, length, _WALL), _SHELL, name=f"bin_{i}")
        for sign in (-1, 1):
            _box(
                world,
                (x + sign * (HALF_X + _WALL / 2), y, z),
                (_WALL, length, h),
                _SHELL,
                name=f"rim_{i}_x{sign}",
            )
            _box(
                world,
                (x, y + sign * (HALF_Y + _WALL / 2), z),
                (2 * HALF_X, _WALL, h),
                _SHELL,
                name=f"rim_{i}_y{sign}",
            )
        _label(world, x, y, _WORDS[color])
    if number == 20:
        # A low desktop riser overhangs one edge of the red cube.
        _box(world, (1.32, 0.42, 0.813), (0.124, 0.24, 0.018), _SHELL, name="guard_shelf")
        for i, y in enumerate((0.315, 0.525)):
            _box(world, (1.32, y, 0.772), (0.124, 0.025, 0.064), WOOD, name=f"guard_leg{i}")
