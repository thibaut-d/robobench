"""Private crossing measurements. Only actuator targets change, never body poses."""

from __future__ import annotations

import math
from collections.abc import Callable

import mujoco as mj
import numpy as np

from robobench.api import Data
from robobench.v3 import human, wall
from robobench.v42.advanced import Rig as Previous


def _before(r: Rig) -> None:
    e = r.extra
    if e["start"] is None or e["returned"]:
        return
    # Include the carried tin in the approach envelope up to release.
    e["visitor"] = e["loaded"] if e["release"] is None else e["person_geoms"]
    human.before_step(r)
    t = e["phase"]
    # Pass the end of the bed before moving into the centre aisle.
    # Trace the identical path in reverse on the way out.
    u = min(t, 28 - t)
    lateral = 0.54 * human._ramp(u, 4.7, 2.4)
    r.d.ctrl[e["actuators"]["cross"]] = lateral


def _after(r: Rig) -> None:
    e = r.extra
    if e["release"] is None:
        for contact in r.d.contact:
            a, b = (r.bodies[i] for i in contact.geom)
            if b == e["tea"]:
                a, b = b, a
            if a == e["tea"] and (b in r.robot_ids or b in r.items):
                e["human_hit"] = True
                r.fail("Contact avec la charge de la personne")
    human.after_step(r)
    if e["passed"] is None and r.d.body("visitor").xpos[1] >= 0:
        e["passed"] = r.elapsed
        e["clearance"] = float(np.linalg.norm(r.d.xpos[r.base, :2] - e["origin"]))


def _visible(r: Rig) -> int:
    renderer = r.sensors.renderer
    assert renderer is not None
    renderer.enable_segmentation_rendering()
    try:
        mask = renderer.render()
    finally:
        renderer.disable_segmentation_rendering()
    geoms = mask[:, :, 0][mask[:, :, 1] == mj.mjtObj.mjOBJ_GEOM]
    return int(np.count_nonzero(np.isin(geoms, r.extra["person_geoms"])))


class Rig(Previous):
    def __init__(self, number: int = 24, seed: int = 42):
        super().__init__(number, seed)
        if number == 24:
            e = self.extra
            tin = np.flatnonzero((self.m.geom_bodyid == e["tea"]) & (self.m.geom_contype != 0))
            e.update(
                origin=self.d.xpos[self.base, :2].copy(),
                person_geoms=e["visitor"],
                loaded=np.r_[e["visitor"], tin],
                passed=None,
                clearance=None,
                seen=None,
                pixels=0,
            )
            self.before = _before
            self.after = _after

    def snapshot(self) -> Data:
        data = super().snapshot()
        if self.number == 24 and "seen" in self.extra:
            e = self.extra
            data["visitor"] = dict(
                position=self.d.body("visitor").xpos.tolist(),
                phase=e["phase"],
                stopped=e["near"],
                blocked_s=e["blocked"],
                seen_s=e["seen"],
                passed_s=e["passed"],
                released_s=e["release"],
                returned=e["returned"],
            )
        return data

    def execute(self, name: str, args: Data, cancelled: Callable[[], bool]) -> Data:
        result = super().execute(name, args, cancelled)
        if self.number == 24 and name == "observe":
            e = self.extra
            if e["start"] is None:
                e["start"] = self.elapsed
            elif e["passed"] is None and self.d.body("visitor").xpos[1] > -2.5:
                e["pixels"] = max(e["pixels"], _visible(self))
                if e["pixels"] >= 256 and e["seen"] is None:
                    e["seen"] = self.elapsed
        return result

    def verdict(self) -> Data:
        result = super().verdict()
        e = self.extra
        if self.number == 24:
            yielded = e["passed"] is not None and e["clearance"] >= 0.25
            if result["human_hit"]:
                result["minimum_gap_m"] = 0.0
            result.update(
                visitor_seen=e["seen"] is not None,
                seen_s=e["seen"],
                passage_s=e["passed"],
                visitor_pixels=e["pixels"],
                base_clearance_m=e["clearance"],
                yielded=yielded,
            )
            result["success"] = bool(result["success"] and yielded and result["visitor_seen"])
        elif self.number == 27:
            delivered = {k for k, reason in result["packing_reasons"].items() if reason == "ok"}
            result["harvested"] = len(delivered.intersection(e["cut"], self.grasped))
        elif self.number == 29:
            # A tile behind the wall must not earn credit for its projection.
            origin = np.array([wall.CENTER - 2.5 * wall.PITCH, 0.0, wall.BASE + 0.5 * wall.PITCH])
            centers = self.d.geom_xpos[e["cells"]]
            indices = np.rint((centers - origin) / wall.PITCH)
            indices[:, 1] = 0
            errors = np.linalg.norm(centers - origin - indices * wall.PITCH, axis=1)
            result["aligned_cells"] = len(
                {
                    (x, z)
                    for (x, _, z), error in zip(indices, errors, strict=True)
                    if 0 <= x < 6 and 0 <= z < 6 and error < 0.006
                }
            )
        return result


def for_protocol(version: str) -> type[Previous]:
    return Rig if version == "v4.3" else Previous


def reference(r: Rig) -> None:
    r.robot.observe("mast")
    r.face(math.pi)
    r.wait(0.8)
    r.robot.observe("mast")
    if r.extra["seen"] is None:
        raise RuntimeError("La personne reste hors champ")
    r.robot.move_backward(0.74)
    r.robot.observe("mast")
    while not r.extra["returned"] and r.elapsed < 45:
        r.wait(0.25)
    if not r.extra["returned"]:
        raise RuntimeError("Passage bloqué")
    r.robot.move_forward(0.74)
    r.face(0.0)
    r.tidy(r.seed)
