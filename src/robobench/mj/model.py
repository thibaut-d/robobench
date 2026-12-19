"""Compose the upstream arm and four-bar gripper without changing their source files."""

from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from .assets import verified
from .scenes import populate

ARM_JOINTS = ("shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3")
HOME = np.array([np.pi, -np.pi / 2, np.pi / 2, -np.pi / 2, -np.pi / 2, np.pi])
STOW = np.array([np.pi, -2.35, 2.45, -np.pi / 2 - 0.10, -np.pi / 2, np.pi])


def node(parent: ET.Element, key: str) -> ET.Element:
    item = parent.find(key)
    if item is None:
        raise ValueError(f"Missing Menagerie element {key}")
    return item


def compose(scene: str) -> ET.Element:
    """Create the robot before any scene-specific geometry is added."""
    folder = verified()
    arm = ET.parse(folder / "universal_robots_ur10e" / "ur10e.xml").getroot()
    hand = ET.parse(folder / "robotiq_2f85" / "2f85.xml").getroot()
    arm.remove(node(arm, "keyframe"))
    node(arm, "compiler").attrib.pop("meshdir")
    node(arm, "option").attrib.update(timestep="0.002", cone="elliptic", impratio="10")
    for tree, sub in [(arm, "universal_robots_ur10e"), (hand, "robotiq_2f85")]:
        for mesh in tree.findall("asset/mesh"):
            mesh.set("file", (folder / sub / "assets" / mesh.attrib["file"]).as_posix())
    # Resolve class, material and body name collisions between the two descriptions.
    for element in hand.iter():
        for key in ("class", "material", "name", "body1", "body2"):
            if element.get(key) in ("collision", "visual", "black", "base"):
                element.set(key, "grip_" + element.attrib[key])
    for key in ("default", "asset", "actuator"):
        node(arm, key).extend(node(hand, key))
    for key in ("contact", "tendon", "equality"):
        arm.append(node(hand, key))
    wrist = node(arm, ".//body[@name='wrist_3_link']")
    mount = node(hand, "worldbody/body")
    mount.attrib.update(pos="0 .121 0", quat="-1 1 0 0")
    wrist.append(mount)
    palm = node(mount, "body")
    node(palm, "site").set("pos", "0 0 .138")
    ET.SubElement(
        palm,
        "camera",
        name="wrist",
        pos=".095 0 .025",
        xyaxes="0 -1 0 -.83 0 -.56",
        fovy="73.739795",
    )
    world = node(arm, "worldbody")
    body = node(world, "body")
    if scene != "fixed":
        from .mobile import add_base

        world.remove(body)
        body.set("pos", "0 0 .5")
        add_base(arm).append(body)
    else:
        ET.SubElement(
            world,
            "camera",
            name="mast",
            pos="-.31 -.35 1.4",
            xyaxes=".35 -1 0 1.2 .42 1.1",
            fovy="73.739795",
        )
    return arm


def build(scene: str, seed: int) -> mj.MjModel:
    arm = compose(scene)
    populate(arm, scene, seed)
    return mj.MjModel.from_xml_string(ET.tostring(arm, encoding="unicode"))
