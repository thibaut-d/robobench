"""Operator-only checks for the standard course."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from robobench.api import Data

if TYPE_CHECKING:
    from robobench.mj import Simulator


def observation(sim: Simulator, camera: str, before: list[float] | None) -> Data:
    """Re-render the exact returned frame privately, without advancing physics."""
    import mujoco as mj
    import numpy as np

    renderer = sim.sensors.renderer
    if renderer is None:
        raise RuntimeError("Image absente")
    renderer.enable_segmentation_rendering()
    try:
        pixels = renderer.render()
    finally:
        renderer.disable_segmentation_rendering()
    ids = pixels[:, :, 0][pixels[:, :, 1] == mj.mjtObj.mjOBJ_GEOM]
    counts = np.bincount(sim.m.geom_bodyid[ids], minlength=sim.m.nbody)
    sample = sim.snapshot()
    return dict(
        time=sample["time"],
        robot=sample["robot"],
        moved=before is not None,
        displacement_m=math.dist(before, sample["objects"]["red1"]) if before is not None else None,
        camera=camera,
        visible=[name for body, name in sim.items.items() if counts[body] >= 16],
    )


def stable_buffer(history: list[Data]) -> bool:
    """Require a continuous, released blue cube placement before the first red grasp."""
    from robobench.mj.constrained import BUFFER, REST

    start = None
    origin = None
    previous = None
    for row in history:
        if "safety" not in row:
            return False
        x, y, z = row["objects"]["blue1"]
        t = row["time"]
        if (
            "blue1" in row["contacts"]
            or abs(z - REST) >= 0.004
            or abs(x - BUFFER[0]) > 0.05
            or abs(y - BUFFER[1]) > 0.05
        ):
            start = origin = None
        elif (
            origin is None
            or previous is None
            or not 0 <= t - previous <= 0.15
            or math.dist(origin, (x, y, z)) > 0.005
        ):
            start, origin = t, (x, y, z)
        if "red1" in row["safety"]["grasped"]:
            return bool(start is not None and t - start >= 0.30 - 1e-8 and row["safety"]["ordered"])
        previous = t
    return False
