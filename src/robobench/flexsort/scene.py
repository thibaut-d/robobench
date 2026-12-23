"""Add three free elastic protective inserts between the rigid packages."""

from math import asin, cos, radians, sin
from xml.etree import ElementTree as ET

from robobench.mj.model import node
from robobench.sorting import scene as original
from robobench.sorting.line import Z

INSERTS = ((0.898, 0.536, 16, 6000), (0.765, 1.923, -15, 2800), (0.812, 2.788, 29, 13000))
SOFT = tuple(f"foam{i}" for i in range(len(INSERTS)))
KEYS = (*original.KEYS, *SOFT)
BATCH = (
    *original.BATCH,
    *(original.Piece("foam", "PLAST", 0.052, 0.032, (0.73, 0.34, 0.92), "PP") for _ in INSERTS),
)

SUPPORTS = {22: 27, 25: 23, 17: 16}


def scatter_slopes(w: ET.Element) -> None:
    """Set free-body starting poses before compilation. Local +X points uphill."""

    def pose(j: int, x: float, y: float, z: float, yaw: float, pitch: float = 0.0) -> None:
        body = node(w, f"body[@name='{KEYS[j]}']")
        c, s = cos(yaw / 2), sin(yaw / 2)
        a, b = cos(pitch / 2), sin(pitch / 2)
        body.set("pos", f"{x} {y} {Z + z + 0.001}")
        body.set("quat", f"{c * a} {s * b} {-c * b} {s * a}")

    def lean(
        j: int, x: float, y: float, heading: float, height: float, edge: float, overhang: float
    ) -> None:
        # Distance along the underside to the load-bearing edge of the lower object.
        length = 0.151 if j == 22 else 0.145
        yaw = radians(heading)
        pitch = asin(height / (length - overhang))
        pose(j, x, y, length / 2 * sin(pitch) + 0.0005, yaw, pitch)
        dist = (length / 2 - overhang) * cos(pitch) + edge
        pose(SUPPORTS[j], x + dist * cos(yaw), y + dist * sin(yaw), 0.0, yaw)

    # Roof of the toy, lip of the cup, rolled rim of the crushed can.
    lean(22, 0.953, 0.096, 99, 0.057, 0.0145, 0.016)
    lean(25, 0.848, 0.638, 170, 0.069, 0.031, 0.015)
    lean(17, 0.890, 2.489, 154, 0.030, 0.048, 0.019)
    pose(24, 0.960, 0.680, 0.0, radians(97))
    pose(28, 0.963, 0.769, 0.0, radians(9))
    pose(15, 0.833, 2.65, 0.0, radians(135))


def build() -> ET.Element:
    root = original.build()
    node(root, "option").set("integrator", "discrete")
    ft = node(root, ".//body[@name='grip_base']")
    ET.SubElement(ft, "site", name="wrist_ft", size=".003")
    sensor = ET.SubElement(root, "sensor")
    for kind in ("force", "torque"):
        ET.SubElement(sensor, kind, name="tool_" + kind, site="wrist_ft")
    w = node(root, "worldbody")
    scatter_slopes(w)
    for name, (x, y, angle, k) in zip(SOFT, INSERTS, strict=True):
        a = radians(angle) / 2
        obj = ET.SubElement(
            w,
            "flexcomp",
            name=name,
            type="grid",
            count="5 4 3",
            spacing=".020 .020 .025",
            pos=f"{x} {y} {Z + 0.027}",
            quat=f"{cos(a)} 0 0 {sin(a)}",
            mass=".055",
            dim="3",
            dof="trilinear",
            radius=".001",
            rgba=".73 .34 .92 1",
        )
        ET.SubElement(obj, "elasticity", young=str(k), poisson=".28", damping=".006")
        ET.SubElement(obj, "contact", selfcollide="none", friction="1 .003 .0001", solref=".005 1")
    return root
