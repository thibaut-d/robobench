"""An endless modular conveyor driven by forces on its individual slats."""

import math
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from robobench.mj.scenes import DECOR, _box
from robobench.v3.factory import INK, SILVER, YELLOW

X = 0.865
Z = 0.76
LENGTH = 3.8
EXIT = -0.78
R = 0.3 / math.pi
PITCH = 0.1
N = 82
LIMIT = 0.20
ACC = 0.45


def track(s: np.ndarray) -> np.ndarray:
    """Centre coordinates on two tangents and two return arcs."""
    p = (s + LENGTH) % (N * PITCH)
    a = np.clip((p - LENGTH) / R, 0, math.pi)
    b = np.clip((p - 2 * LENGTH - 0.3) / R, 0, math.pi)
    y = (
        EXIT
        + np.maximum(0.0, LENGTH - p)
        + np.clip(p - LENGTH - 0.3, 0.0, LENGTH)
        + R * (np.sin(b) - np.sin(a))
    )
    z = Z - 0.009 - R + R * (np.cos(a) + 1 - np.cos(b))
    return np.column_stack((y, z))


PHASE = np.arange(N) * PITCH
HOME = track(PHASE)


def build(w: ET.Element) -> None:
    for j, (y, z) in enumerate(HOME):
        b = ET.SubElement(w, "body", name=f"slat{j}", pos=f"{X} {y} {z}", gravcomp="1")
        for axis in ("0 1 0", "0 0 1"):
            ET.SubElement(b, "joint", type="slide", axis=axis)
        _box(
            b,
            (0.0, 0.0, 0.0),
            (0.332, PITCH - 0.0003, 0.018),
            (0.104, 0.163, 0.164) if j % 2 else (0.125, 0.186, 0.19),
            contype="2",
            conaffinity="1",
            mass="1",
            friction="1.25 .004 .0001",
            name=f"rubber{j}",
        )
        if j % 4 == 0:
            for side in (-1, 1):
                _box(b, (0.145 * side, 0.0, 0.0092), (0.013, 0.066, 0.0003), YELLOW, **DECOR)
    # A low-friction discharge shoe keeps thin items out of the return.
    # This fixed guide shares the roller envelope and only contacts the load and robot.
    _box(
        w,
        (X, EXIT - 0.129, 0.630),
        (0.33, 0.299, 0.008),
        SILVER,
        quat=".891007 0.453990 0 0",
        name="chute",
        priority="2",
        friction=".21 .003 .0001",
        contype="4",
        conaffinity="1",
    )
    for sign in (-1, 1):
        x = X + sign * 0.181
        _box(w, (x, EXIT + 2, 0.676), (0.027, 4.24, 0.222), INK)
        _box(w, (x, EXIT + 2, 0.782), (0.028, 4.23, 0.009), SILVER, **DECOR)
        for y in (-0.65, 0.80, 2.1, 3.10):
            _box(w, (x, y, 0.287), (0.027, 0.071, 0.574), SILVER)
            _box(w, (x, y, 0.03), (0.114, 0.129, 0.06), INK)
        for y in (EXIT, EXIT + LENGTH):
            ET.SubElement(
                w,
                "geom",
                DECOR,
                type="cylinder",
                pos=f"{x} {y} .656",
                size=".064 .021",
                zaxis="1 0 0",
                rgba=".64 .67 .68 1",
            )
    _box(w, (X, 1.22, 0.65), (0.33, 4.0, 0.139), INK, **DECOR)


class Drive:
    def __init__(self, m: mj.MjModel, d: mj.MjData):
        self.target = self.speed = self.distance = 0.0
        self.d = d
        self.dt = m.opt.timestep
        first = m.body("slat0")
        q, v = int(first.jntadr[0]), int(first.dofadr[0])
        adr = m.jnt_qposadr[q]
        self.q = d.qpos[adr : adr + 2 * N].reshape(-1, 2)
        self.v = d.qvel[v : v + 2 * N].reshape(-1, 2)
        self.force = d.qfrc_applied[v : v + 2 * N].reshape(-1, 2)
        self.previous = HOME

    def advance(self) -> None:
        dv = self.dt * ACC
        self.speed += min(dv, max(-dv, self.target - self.speed))
        self.distance += self.dt * self.speed
        desired = track(PHASE + self.distance)
        velocity = (desired - self.previous) / self.dt
        self.force[:] = 45000 * (desired - HOME - self.q) + 330 * (velocity - self.v)
        self.previous = desired

    def status(self) -> dict[str, float]:
        return dict(
            speed_m_s=round(self.speed, 5), target_m_s=self.target, travel_m=round(self.distance, 5)
        )
