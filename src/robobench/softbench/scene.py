"""Five free trilinear elastic samples. Only Young's modulus and colour vary."""

from xml.etree import ElementTree as ET

from robobench.mj.model import compose, node
from robobench.mj.scenes import DECOR, _box, _style
from robobench.v3.factory import CERAMIC, INK, SILVER, TEAL, hall

YOUNG = (2800, 6000, 13000, 28000, 60000)
COLORS = (
    (0.06, 0.65, 0.79),
    (0.28, 0.73, 0.32),
    (0.98, 0.68, 0.08),
    (0.93, 0.22, 0.11),
    (0.56, 0.29, 0.84),
)
NAMES = ("cyan", "vert", "jaune", "rouge", "violet")
Y = (0.34, 0.17, 0.0, -0.17, -0.34)
SOURCE = 0.824
DEST = 0.546
TOP = 0.75
MASS = 0.055


def build() -> str:
    root = compose("room")
    node(root, "option").set("integrator", "discrete")
    w = node(root, "worldbody")
    _style(root, node(root, "asset"), w, "bench")
    hall(root, 21)
    node(w, "body[@name='chassis']/camera[@name='mast']").set("xyaxes", "0 -1 0 1 0 1.04")
    ft = node(root, ".//body[@name='grip_base']")
    ET.SubElement(ft, "site", name="wrist_ft", size=".003")
    sensor = ET.SubElement(root, "sensor")
    for kind in ("force", "torque"):
        ET.SubElement(sensor, kind, name="tool_" + kind, site="wrist_ft")
    _box(w, (0.685, 0.0, TOP - 0.045), (0.56, 1.08, 0.066), INK)
    _box(w, (0.685, 0.0, TOP - 0.011), (0.565, 1.086, 0.01), CERAMIC)
    for x in (0.46, 0.91):
        for y in (-0.474, 0.474):
            _box(w, (x, y, 0.337), (0.042, 0.042, 0.674), SILVER)
            _box(w, (x, y, 0.025), (0.061, 0.061, 0.05), INK)
    for s in (-1, 1):
        _box(w, (0.685, s * 0.527, TOP - 0.004), (0.564, 0.026, 0.004), TEAL)
    for i, (y, c, young) in enumerate(zip(Y, COLORS, YOUNG, strict=True)):
        for x in (DEST, SOURCE):
            _box(
                w,
                (x, y, TOP - 0.003),
                (0.198, 0.145, 0.006),
                INK,
                name=f"seat{i}" if x == DEST else f"start{i}",
            )
            for s in (-1, 1):
                _box(w, (x + s * 0.093, y, TOP + 0.00015), (0.009, 0.139, 0.0003), c, **DECOR)
                if x == DEST:
                    _box(w, (x, y + s * 0.067, TOP + 0.00015), (0.18, 0.005, 0.0003), c, **DECOR)
            if x == DEST:
                for dx in (-0.03, 0.0, 0.03):
                    _box(w, (x + dx, y, TOP + 0.0002), (0.003, 0.051, 0.0004), SILVER, **DECOR)
        for k in range(3):
            for s in (-1, 1):
                _box(
                    w,
                    (0.672 + 0.016 * k, y + 0.006 * s, TOP - 0.0053),
                    (0.004, 0.016, 0.0005),
                    TEAL,
                    quat=f".924 0 0 {-s * 0.3827}",
                    **DECOR,
                )
        fc = ET.SubElement(
            w,
            "flexcomp",
            name=f"sample{i}",
            type="grid",
            count="5 4 3",
            spacing=".020 .020 .025",
            pos=f"{SOURCE} {y} {TOP + 0.027}",
            mass=str(MASS),
            dim="3",
            dof="trilinear",
            radius=".001",
            rgba=" ".join(map(str, c)) + " 1",
        )
        ET.SubElement(fc, "elasticity", young=str(young), poisson=".28", damping=".006")
        ET.SubElement(fc, "contact", selfcollide="none", friction="1 .003 .0001", solref=".005 1")
    return ET.tostring(root, encoding="unicode")
