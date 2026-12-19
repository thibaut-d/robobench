"""Independent, gravity-only fit test for the proposed small-batch phone stand."""

from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np
import pytest


def stand(variant: str, gauge: float) -> tuple[mj.MjModel, mj.MjData]:
    """Lengths in mm. Positive Y points from the front stop towards the backrest."""
    channel = {"A": 10, "B": 16}[variant]
    root = ET.fromstring("""
    <mujoco>
      <option timestep="0.002" gravity="0 0 -9.81" cone="elliptic" impratio="10"/>
      <visual><global offwidth="800" offheight="800"/><quality offsamples="4"/></visual>
      <worldbody>
        <light pos="-0.4 -0.5 0.9" dir="0.4 0.5 -1" diffuse=".62 .62 .62"/>
        <geom type="plane" size=".4 .4 .01" rgba=".2 .27 .35 1"/>
      </worldbody>
    </mujoco>""")
    world = root.find("worldbody")
    assert world is not None

    def mm(*values: float) -> str:
        return " ".join(str(v / 1000) for v in values)

    def body(name: str, y: float, z: float) -> ET.Element:
        item = ET.SubElement(world, "body", name=name, pos=mm(0, y, z))
        ET.SubElement(item, "freejoint")
        return item

    def box(
        obj: ET.Element, x: float, y: float, z: float, w: float, depth: float, h: float, color: str
    ) -> None:
        ET.SubElement(
            obj,
            "geom",
            type="box",
            pos=mm(x, y, z),
            size=mm(w / 2, depth / 2, h / 2),
            rgba=color + " 1",
            density="900",
            solref=".006 1",
        )

    base = body("base", 0, 0)
    color = ".10 .53 .58" if variant == "A" else ".48 .27 .78"
    box(base, 0, 0, 4, 66, 80, 8, color)
    for sign in (-1, 1):
        box(base, 30 * sign, 0, 15, 6, 80, 14, color)
    # Two 54 x 12 mm grooves, with a solid bridge between them.
    bridge = channel - 2
    box(base, 0, 0, 15, 54, bridge, 14, color)
    depth = 40 - bridge / 2 - 12
    for sign in (-1, 1):
        box(base, 0, sign * (40 - depth / 2), 15, 54, depth, 14, color)
    for key, sign, height in (("back", 1, 100), ("stop", -1, 36)):
        item = body(key, sign * (channel / 2 + 5), 10 + height / 2)
        box(item, 0, 0, 0, 50, 10, height, ".98 .54 .16" if sign < 0 else ".24 .72 .82")
    # The oversized control strikes the backrest instead of entering the channel.
    probe = body("gauge", 0, 143)
    box(probe, 0, 0, 0, 44, gauge, 60, ".78 .84 .90")
    m = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    return m, mj.MjData(m)


@pytest.mark.mujoco
@pytest.mark.parametrize(
    ("variant", "width", "fits"), [("A", 9, True), ("B", 15, True), ("A", 15, False)]
)
def test_stand_fit(variant: str, width: float, fits: bool) -> None:
    m, d = stand(variant, width)
    assert m.nv == 24 and not m.neq
    mj.mj_step(m, d, nstep=1500)
    mj.mj_forward(m, d)
    assert abs(d.body("back").xpos[2] - 0.058) < 0.001
    assert abs(d.body("stop").xpos[2] - 0.026) < 0.001
    probe = d.body("gauge")
    offset = probe.xpos - d.body("base").xpos
    seated = np.linalg.norm(offset - [0, 0, 0.052]) < 0.001 and probe.xmat[8] > 0.999
    assert bool(seated) == fits
    if fits:
        assert np.max(np.abs(d.qvel)) < 0.01
