"""Original procedural everyday objects. Dimensions in metres, all poses initial only."""

from dataclasses import dataclass
from xml.etree import ElementTree as ET

from robobench.scenes import V

from .scenes import DECOR, _box, _xyz


@dataclass(frozen=True)
class Item:
    label: str
    dims: V
    center: V
    mass: float
    south: bool = False


HOUSEHOLD = {
    "book": Item("LIVRE BLEU", (0.126, 0.068, 0.04), (1.382, 0.14, 0.76), 0.115),
    "camera": Item("APPAREIL PHOTO", (0.089, 0.056, 0.054), (1.382, 0.14, 0.807), 0.092),
    "shampoo": Item("FLACON ROSE", (0.066, 0.05, 0.128), (0.762, 0.544, 0.064), 0.095),
    "car": Item("AUTO JAUNE", (0.116, 0.058, 0.052), (1.67, 1.08, 0.496), 0.072),
    "mug": Item("TASSE VERTE", (0.096, 0.064, 0.082), (-1.396, -0.302, 0.781), 0.091),
    "tea": Item("BOÎTE DE THÉ", (0.062, 0.062, 0.083), (-0.736, 0.57, 0.0415), 0.068),
    "clock": Item("RÉVEIL MENTHE", (0.106, 0.058, 0.084), (0.49, -1.621, 0.852), 0.098, True),
    "remote": Item("TÉLÉCOMMANDE TV", (0.146, 0.048, 0.038), (0, -1.51, 0.019), 0.073, True),
}
DARK = (0.085, 0.11, 0.15)
METAL = (0.65, 0.72, 0.76)
WHITE = (0.98, 0.94, 0.84)
YELLOW = (0.99, 0.68, 0.045)
MINT = (0.21, 0.79, 0.72)
RED = (0.88, 0.102, 0.069)


def populate(world: ET.Element) -> None:
    for key, item in HOUSEHOLD.items():
        body = ET.SubElement(
            world,
            "body",
            name=key,
            pos=_xyz(item.center),
            quat="1 0 0 -1" if item.south else "1 0 0 0",
        )
        ET.SubElement(body, "freejoint")
        _shape(body, key, item)


def _shape(body: ET.Element, key: str, item: Item) -> None:
    def patch(p: V, dims: V, color: V) -> None:
        _box(body, p, dims, color, **DECOR)

    def disk(
        p: V, radius: float, half: float, color: V, axis: str = "0 0 1", fraction: float = 0
    ) -> None:
        attrs = {"mass": str(item.mass * fraction)} if fraction else DECOR
        ET.SubElement(
            body,
            "geom",
            attrs,
            type="cylinder",
            pos=_xyz(p),
            size=f"{radius} {half}",
            zaxis=axis,
            rgba=_xyz(color) + " 1",
        )

    def solid(p: V, dims: V, color: V, fraction: float = 1) -> None:
        _box(body, p, dims, color, mass=str(item.mass * fraction))

    origin = (0.0, 0.0, 0.0)
    if key == "book":
        blue = (0.06, 0.22, 0.59)
        solid(origin, item.dims, blue)
        patch((0, -0.0009, 0), (0.1265, 0.067, 0.033), WHITE)
        patch((0, 0.033, 0), (0.126, 0.003, 0.04), blue)
        for x in (-0.047, 0.047):
            patch((x, 0, 0.0201), (0.002, 0.059, 0.0002), YELLOW)
        for x in (-0.019, -0.012, -0.005):
            patch((x, 0, 0.0201), (0.003, 0.04, 0.0002), WHITE)
        disk((0.022, 0, 0.0201), 0.012, 0.0001, YELLOW)
    elif key == "camera":
        solid(origin, item.dims, DARK)
        patch((0, 0, 0.023), (0.09, 0.057, 0.008), METAL)
        disk((-0.006, -0.028, 0), 0.023, 0.001, METAL, "0 1 0")
        disk((-0.006, -0.029, 0), 0.019, 0.001, DARK, "0 1 0")
        disk((-0.006, -0.030, 0), 0.013, 0.001, (0.12, 0.34, 0.48), "0 1 0")
        disk((0.029, 0, 0.027), 0.008, 0.001, RED)
        patch((-0.021, 0, 0.027), (0.023, 0.016, 0.002), DARK)
        patch((0, 0.028, 0), (0.059, 0.001, 0.038), (0.18, 0.28, 0.35))
    elif key == "shampoo":
        pink = (0.94, 0.26, 0.45)
        solid((0, 0, -0.011), (0.066, 0.05, 0.106), pink, 0.91)
        disk((0, 0, 0.053), 0.019, 0.011, WHITE, fraction=0.09)
        disk((0, 0, 0.064), 0.015, 0.0003, pink)
        for s in (-1, 1):
            patch((0, s * 0.025, -0.009), (0.049, 0.001, 0.057), WHITE)
            disk((0, s * 0.026, -0.004), 0.015, 0.0005, pink, "0 1 0")
            patch((0, s * 0.026, -0.027), (0.032, 0.001, 0.003), DARK)
    elif key == "car":
        solid((0, 0, -0.009), (0.116, 0.058, 0.034), YELLOW, 0.72)
        solid((0.003, 0, 0.017), (0.066, 0.048, 0.018), DARK, 0.28)
        patch((0.003, 0, 0.026), (0.066, 0.048, 0.001), YELLOW)
        for s in (-1, 1):
            patch((0.003, s * 0.024, 0.017), (0.005, 0.001, 0.018), YELLOW)
            patch((-0.058, s * 0.019, 0.001), (0.001, 0.012, 0.007), WHITE)
            for x in (-0.038, 0.038):
                disk((x, s * 0.029, -0.012), 0.014, 0.001, DARK, "0 1 0")
                disk((x, s * 0.03, -0.012), 0.007, 0.001, METAL, "0 1 0")
    elif key == "mug":
        green = (0.10, 0.54, 0.32)
        disk((-0.016, 0, 0), 0.032, 0.041, green, fraction=0.84)
        disk((-0.016, 0, 0.041), 0.029, 0.0002, (0.06, 0.16, 0.12))
        for z in (-0.024, 0.024):
            solid((0.03, 0, z), (0.032, 0.011, 0.01), green, 0.045)
        solid((0.043, 0, 0), (0.01, 0.011, 0.048), green, 0.07)
        disk((-0.016, 0, 0.039), 0.0322, 0.0015, WHITE)
    elif key == "tea":
        disk(origin, 0.031, 0.0415, RED, fraction=1)
        for z in (-0.039, 0.037):
            disk((0, 0, z), 0.0313, 0.002, YELLOW)
        disk((0, 0, 0.0415), 0.029, 0.0002, YELLOW)
        disk((0, 0, 0.0418), 0.022, 0.0002, RED)
        for s in (-1, 1):
            disk((0, s * 0.031, 0), 0.019, 0.0005, WHITE, "0 1 0")
            disk((0, s * 0.032, 0), 0.011, 0.0005, (0.17, 0.54, 0.31), "0 1 0")
    elif key == "clock":
        solid(origin, item.dims, MINT)
        for s in (-1, 1):
            disk((0, s * 0.029, 0), 0.037, 0.0005, DARK, "0 1 0")
            disk((0, s * 0.030, 0), 0.033, 0.0005, WHITE, "0 1 0")
            patch((0.009, s * 0.031, 0), (0.021, 0.001, 0.004), DARK)
            patch((0, s * 0.031, 0.012), (0.003, 0.001, 0.025), DARK)
            disk((0, s * 0.032, 0), 0.004, 0.0005, RED, "0 1 0")
        patch((0, 0, 0.042), (0.038, 0.023, 0.002), WHITE)
    elif key == "remote":
        solid(origin, item.dims, DARK)
        disk((0.058, 0.012, 0.019), 0.006, 0.001, RED)
        disk((0.03, 0, 0.019), 0.016, 0.001, METAL)
        disk((0.03, 0, 0.020), 0.01, 0.001, DARK)
        for i in range(4):
            for j in (-1, 0, 1):
                disk((-0.009 - i * 0.016, j * 0.013, 0.019), 0.004, 0.001, WHITE)
    else:
        raise ValueError(key)
