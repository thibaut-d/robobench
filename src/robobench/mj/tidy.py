"""Fixed pick-and-sort fixtures. Labels are physical scene graphics, never tool text."""

from itertools import groupby
from xml.etree import ElementTree as ET

from robobench.scenes import V

from .household import HOUSEHOLD
from .scenes import DECOR, _box

# Interior clearance measured from the inner faces of the four walls.
HALF_X, HALF_Y = 0.112, 0.103
BOTTOM, TOP = 0.748, 0.818
ROOM_TOP = 0.94
_WALL = 0.008
_SHELL = (0.32, 0.42, 0.48)
_WORDS = {"red": "ROUGE", "blue": "BLEU", "green": "VERT", "yellow": "JAUNE"}
_GLYPHS = {
    # Seven rows of five bits. Use generic blocks without font or texture dependencies.
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (15, 16, 16, 16, 16, 16, 15),
    "D": (30, 17, 17, 17, 17, 17, 30),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "P": (30, 17, 17, 30, 16, 16, 16),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "É": (2, 4, 31, 16, 30, 16, 31),
    "Î": (4, 10, 14, 4, 4, 4, 14),
    " ": (0,) * 7,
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
        return {key: item.center for key, item in HOUSEHOLD.items()}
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
        keys = list(HOUSEHOLD)
        if seed == 43:
            keys = keys[3::-1] + keys[:3:-1]
        slots = [(s * 1.635, s * y) for s in (1, -1) for y in (0.45, 0.15, -0.15, -0.45)]
        return dict(zip(keys, slots, strict=True))
    else:
        raise ValueError(number)
    if seed % 2:
        colors = colors[1:] + colors[:1] if number == 19 else [*colors[1::-1], *colors[3:1:-1]]
    return dict(zip(colors, centers, strict=True))


def destinations(number: int, seed: int) -> dict[str, tuple[float, float]]:
    bins = _bins(number, seed)
    if number == 20:
        return bins
    return {name: bins[name[:-1]] for name in positions(number)}


def _label(world: ET.Element, x: float, y: float, text: str, height: float) -> None:
    # Normal faces the mobile base. Reverse the horizontal direction on the far table.
    side = 1 if x > 0 else -1
    front = x - side * (HALF_X + _WALL)
    z = BOTTOM + height / 2
    _box(world, (front - side * 0.0005, y, z), (0.001, 0.202, height - 0.002), (1, 1, 1), **DECOR)
    lines = text.split(maxsplit=1)
    for i, word in enumerate(lines):
        _line(
            world,
            word,
            front,
            side,
            y,
            z + ((len(lines) - 1) / 2 - i) * height / len(lines),
            height / len(lines),
        )


def _line(
    world: ET.Element, word: str, front: float, side: int, y: float, z: float, height: float
) -> None:
    w = min(0.0065, 0.19 / (6 * len(word) - 1))
    h = min(0.008, height / 8.75)
    for i, letter in enumerate(word):
        for row, bits in enumerate(_GLYPHS[letter]):
            col = 0
            for value, segment in groupby(f"{bits:05b}"):
                length = len(list(segment))
                if value == "1":
                    offset = (6 * len(word) - 1) / 2 - (6 * i + col + length / 2)
                    _box(
                        world,
                        (front - side * 0.0015, y + side * offset * w, z + (3 - row) * h),
                        (0.001, length * w, h),
                        (0.01, 0.01, 0.01),
                        **DECOR,
                    )
                col += length


def furnish(world: ET.Element, number: int, seed: int) -> None:
    for i, (color, (x, y)) in enumerate(_bins(number, seed).items()):
        width = 2 * (HALF_X + _WALL)
        length = 2 * (HALF_Y + _WALL)
        h = 0.103 if number == 20 else TOP - BOTTOM
        z = BOTTOM + h / 2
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
        _label(world, x, y, HOUSEHOLD[color].label if number == 20 else _WORDS[color], h)
