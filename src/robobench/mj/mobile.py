"""MuJoCo differential base. The chassis pose is only used for sensors and safeguards."""

import xml.etree.ElementTree as ET
from collections.abc import Callable
from math import cos, hypot, pi, sin
from typing import Any

import mujoco as mj
import numpy as np

RADIUS = 0.12
TRACK = 0.53
SUPPORT = 0.32
SIDES = ("left", "right")


def add_base(root: ET.Element) -> ET.Element:
    """Return a free chassis whose reference frame starts at the centre of its footprint."""
    world = root.find("worldbody")
    if world is None:
        world = ET.SubElement(root, "worldbody")
    actuators = root.find("actuator")
    if actuators is None:
        actuators = ET.SubElement(root, "actuator")
    chassis = ET.SubElement(world, "body", name="chassis")
    ET.SubElement(chassis, "freejoint", name="base_free")
    # Mass and inertia come from the component geometries, including the offset mast.
    ET.SubElement(
        chassis,
        "geom",
        type="box",
        size=".4 .225 .19",
        pos="0 0 .31",
        group="1",
        mass="112",
        rgba=".055 .20 .29 1",
    )
    ET.SubElement(
        chassis,
        "geom",
        type="box",
        size=".0175 .0175 .45",
        pos="-.35 -.20 .95",
        group="1",
        mass="2",
        rgba=".19 .25 .28 1",
    )
    # Keep the post at the rear but move the lens ahead of the stowed arm's elbow.
    ET.SubElement(
        chassis,
        "geom",
        type="box",
        size=".105 .0175 .0175",
        pos="-.255 -.20 1.4",
        group="1",
        mass=".5",
        rgba=".19 .25 .28 1",
    )
    ET.SubElement(
        chassis,
        "geom",
        type="box",
        size=".035 .05 .025",
        pos="-.13 -.20 1.4",
        group="1",
        mass=".5",
        rgba=".08 .11 .14 1",
    )
    # MuJoCo cameras look down -Z. Derive camera X and Y from the intended optical axis.
    look = np.array([1.10, 0.20, -0.60])
    right = np.cross(look, [0, 0, 1])
    up = np.cross(right, look)
    axes = np.r_[right / np.linalg.norm(right), up / np.linalg.norm(up)]
    ET.SubElement(
        chassis,
        "camera",
        name="mast",
        pos="-.09 -.20 1.4",
        fovy="73.739795",
        xyaxes=" ".join(map(str, axes)),
    )

    for sign, side in zip((1, -1), SIDES, strict=True):
        # Visual axle spans the housing clearance. The physical hinge is at its centre.
        ET.SubElement(
            chassis,
            "geom",
            type="cylinder",
            size=".033 .032",
            pos=f"0 {sign * 0.219} {RADIUS}",
            quat="1 1 0 0",
            mass="0",
            group="1",
            contype="0",
            conaffinity="0",
            rgba=".22 .29 .32 1",
        )
        body = ET.SubElement(
            chassis, "body", name=f"wheel_{side}", pos=f"0 {sign * TRACK / 2} {RADIUS}"
        )
        joint = f"encoder_{side}"
        ET.SubElement(
            body, "joint", type="hinge", name=joint, axis="0 1 0", damping=".05", armature=".03"
        )
        # A crowned tyre keeps a narrow contact patch during an in-place turn.
        ET.SubElement(
            body,
            "geom",
            type="cylinder",
            size=".114 .03",
            quat="1 1 0 0",
            mass="2.5",
            group="1",
            rgba=".15 .15 .17 1",
        )
        ET.SubElement(
            body,
            "geom",
            type="cylinder",
            size=f"{RADIUS} .009",
            quat="1 1 0 0",
            mass=".5",
            group="1",
            friction="1 .002 .0001",
            rgba=".04 .04 .05 1",
            solref=".006 1",
        )
        ET.SubElement(
            body,
            "geom",
            type="cylinder",
            size=".055 .002",
            pos=f"0 {sign * 0.032} 0",
            quat="1 1 0 0",
            mass="0",
            group="1",
            contype="0",
            conaffinity="0",
            rgba=".40 .52 .57 1",
        )
        ET.SubElement(
            body,
            "geom",
            type="box",
            size=".033 .001 .006",
            pos=f".044 {sign * 0.034} 0",
            mass="0",
            group="1",
            contype="0",
            conaffinity="0",
            rgba=".94 .68 .19 1",
        )
        ET.SubElement(
            actuators,
            "velocity",
            name=f"drive_{side}",
            joint=joint,
            kv="45",
            ctrllimited="true",
            ctrlrange="-3 3",
            forcelimited="true",
            forcerange="-28 28",
        )

    # Passive ball transfers support the fore/aft load without enforcing lateral slip.
    for sign, end in zip((1, -1), ("front", "rear"), strict=True):
        body = ET.SubElement(chassis, "body", name=f"wheel_{end}", pos=f"{sign * SUPPORT} 0 .06")
        ET.SubElement(body, "joint", type="ball", damping=".005")
        ET.SubElement(
            body,
            "geom",
            type="sphere",
            size=".06",
            mass="1",
            group="1",
            rgba=".20 .20 .21 1",
            solref=".006 1",
        )
    return chassis


class Mobile:
    def __init__(self, m: mj.MjModel, d: mj.MjData):
        self.m = m
        self.d = d
        self.body = m.body("chassis").id
        self.motors = [m.actuator(f"drive_{s}").id for s in SIDES]
        self.q = [m.joint(f"encoder_{s}").qposadr[0] for s in SIDES]
        self.v = [m.joint(f"encoder_{s}").dofadr[0] for s in SIDES]
        self.last = d.qpos[self.q]
        self.odom = np.zeros(3)

    def verify(self) -> dict[str, Any]:
        """Check dynamic link inertias and static COM margin to the support diamond."""
        robot = self.m.body_rootid == self.body
        mass = self.m.body_mass[robot]
        inertia = self.m.body_inertia[robot][mass > 0]
        rotation = self.d.xmat[self.body].reshape(3, 3)
        center = rotation.T @ (self.d.subtree_com[self.body] - self.d.xpos[self.body])
        if (
            not np.isfinite(center).all()
            or not np.isfinite(mass).all()
            or not np.isfinite(inertia).all()
            or np.any(inertia <= 0)
            or np.any(mass < 0)
            or mass.sum() <= 0
        ):
            raise RuntimeError("Masses, inerties ou centres de masse invalides")
        margin = (1 - abs(center[0]) / SUPPORT - abs(center[1]) / (TRACK / 2)) / hypot(
            1 / SUPPORT, 2 / TRACK
        )
        if margin < 0.03:
            raise RuntimeError("Marge de stabilité statique insuffisante")
        return {
            "mass_kg": float(mass.sum()),
            "center_m": center.tolist(),
            "margin_m": float(margin),
        }

    def rates(self) -> list[float]:
        return self.d.qvel[self.v].tolist()

    def tick(self) -> None:
        if self.d.xmat[self.body, 8] < cos(0.15):
            self.stop()
            raise RuntimeError("Inclinaison excessive")
        current = self.d.qpos[self.q]
        left, right = (current - self.last) * RADIUS
        self.last = current
        turn = (right - left) / TRACK
        heading = self.odom[2] + turn / 2
        distance = (left + right) * 0.5
        if abs(turn) > 1e-8:
            distance *= sin(turn / 2) / (turn / 2)
        self.odom[0] += distance * cos(heading)
        self.odom[1] += distance * sin(heading)
        self.odom[2] += turn

    def stop(self) -> None:
        self.d.ctrl[self.motors] = 0.0

    def drive(self, name: str, args: dict[str, Any], advance: Callable[[], None]) -> None:
        turn = name == "rotate"
        target = args["angle"] if turn else args["distance"] * (1 if name == "move_forward" else -1)
        start = self.odom.copy()
        self.verify()
        velocity = 0.0
        limit = 0.55 if turn else 0.24
        acceleration = 1.1 if turn else 0.45
        deadline = self.d.time + abs(target) / limit + 5
        last_time = self.d.time - 0.01
        try:
            while self.d.time < deadline:
                delta = self.odom - start
                progress = delta[2] if turn else delta[0] * cos(start[2]) + delta[1] * sin(start[2])
                err = target - progress
                if abs(err) <= min(0.004 if turn else 0.002, abs(target) * 0.25):
                    break
                increment = (self.d.time - last_time) * acceleration
                last_time = self.d.time
                desired = max(-limit, min(limit, 2.4 * err))
                velocity += max(-increment, min(increment, desired - velocity))
                rate = velocity * (TRACK / 2 if turn else 1) / RADIUS
                self.d.ctrl[self.motors] = (-rate if turn else rate, rate)
                advance()
            else:
                raise TimeoutError("Déplacement incomplet")
        finally:
            self.stop()
        for _ in range(25):
            advance()

    def lidar(self) -> dict[str, Any]:
        """Horizontal 2° rays, excluding robot geometry. No geom IDs cross the API."""
        rotation = self.d.xmat[self.body].reshape(3, 3)
        origin = self.d.xpos[self.body] + 0.32 * rotation[:, 2]
        count = 180
        increment = 2 * pi / count
        angles = np.arange(count) * increment
        rays = np.column_stack((np.cos(angles), np.sin(angles), np.zeros(count))) @ rotation.T
        ids = np.empty(count, dtype=np.int32)
        distances = np.empty(count)
        # Scene collision shapes are in group 0. Exclude decorative and robot meshes.
        groups = np.array([1, 0, 0, 0, 0, 0], dtype=np.uint8)
        limit = 8.0
        mj.mj_multiRay(
            self.m,
            self.d,
            origin,
            rays.ravel(),
            groups,
            True,
            -1,
            ids,
            distances,
            None,
            count,
            limit,
        )
        ranges = np.where(distances < 0, limit, np.minimum(distances, limit))
        return {"ranges": ranges.tolist(), "angle_increment": increment, "max_range": limit}
