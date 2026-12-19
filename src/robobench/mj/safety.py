"""Private MuJoCo measurements for constrained manipulation. Never sent to tools."""

import math
from typing import Any

import mujoco as mj
import numpy as np

from robobench.api import Data

# A 60 g cube falling 6 cm reaches ~1.08 m/s. See physical calibration tests.
MAX_DROP = 0.06
MAX_IMPULSE = 0.065
MIN_APPROACH = 0.45
IMPACT_WINDOW = 0.020
MAX_SHIFT = 0.005


def _point_velocity(m: mj.MjModel, d: mj.MjData, body: int, point: np.ndarray) -> np.ndarray:
    """Pre-impact velocity at the contact, including rotation about the tree COM."""
    twist = d.cvel[body]
    return twist[3:] + np.cross(twist[:3], point - d.subtree_com[m.body_rootid[body]])


def _parts(m: mj.MjModel, body: int) -> list[tuple[int, int, np.ndarray]]:
    """Keep the contact geometry of a single free body, excluding visual details."""
    first = int(m.body_geomadr[body])
    parts = []
    for i in range(first, first + int(m.body_geomnum[body])):
        if not (m.geom_contype[i] or m.geom_conaffinity[i]):
            continue
        kind = int(m.geom_type[i])
        if kind not in (mj.mjtGeom.mjGEOM_BOX, mj.mjtGeom.mjGEOM_CYLINDER):
            raise ValueError("Géométrie de rangement non prise en charge")
        parts.append((i, kind, m.geom_size[i].copy()))
    if not parts:
        raise ValueError("Objet sans volume physique")
    return parts


def _bounds(d: mj.MjData, parts: list[tuple[int, int, np.ndarray]]) -> list[list[float]]:
    """World extrema of the union, even with an offset handle or a tilted cylinder."""
    low, high = np.full(3, np.inf), np.full(3, -np.inf)
    for i, kind, size in parts:
        rotation = d.geom_xmat[i].reshape(3, 3)
        if kind == mj.mjtGeom.mjGEOM_BOX:
            extent = np.abs(rotation) @ size
        else:
            # Support of a circular disk plus the projected half-axis of the cylinder.
            extent = size[0] * np.hypot(rotation[:, 0], rotation[:, 1]) + size[1] * np.abs(
                rotation[:, 2]
            )
        low = np.minimum(low, d.geom_xpos[i] - extent)
        high = np.maximum(high, d.geom_xpos[i] + extent)
    return [low.tolist(), high.tolist()]


class Monitor:
    def __init__(self, m: mj.MjModel, d: mj.MjData, items: dict[int, str], number: int, seed: int):
        self.number = number
        self.seed = seed
        self.items = items
        self.parts = {name: _parts(m, i) for i, name in items.items()} if number == 20 else {}
        self.bodies = m.geom_bodyid.tolist()
        self.guards = {i for i in range(m.ngeom) if m.geom(i).name.startswith(("guard_", "rim_"))}
        # These horizontal boards support objects on top. Their undersides remain
        # obstacles, even for a slow-moving load that does not hit the arm.
        self.boards = {
            i: float(m.geom_pos[i, 2])
            for i in range(m.ngeom)
            if number == 20 and m.geom(i).name in ("table0", "table1", "tea_support")
        }
        self.start = {i: d.xpos[i].copy() for i in items}
        self.protected = {
            i for i, name in items.items() if number in (12, 16) and name.startswith("green")
        }
        self.unsupported: dict[int, float] = {}
        self.dropped: set[str] = set()
        self.damage: set[str] = set()
        self.strikes: set[str] = set()
        self.robot_pairs: set[tuple[int, int]] = set()
        self.grasped: set[str] = set()
        self.lifts = dict.fromkeys(items.values(), 0.0)
        self.active: set[tuple[int, int]] = set()
        self.forbidden = 0
        self.max_shift = 0.0
        self.peak = 0.0
        self.impulses: dict[tuple[int, int], tuple[float, float]] = {}
        self.force = np.empty(6)
        self.events: list[Data] = []
        self.ordered = True

    def step(self, m: mj.MjModel, d: mj.MjData, contacts: dict[str, set[str]]) -> None:
        # Count onsets, not steps. Integrate all normal forces on the same pair.
        current: set[tuple[int, int]] = set()
        support: set[int] = set()
        robot_pairs: set[tuple[int, int]] = set()
        impulses: dict[tuple[int, int], tuple[float, float]] = {}
        for j, c in enumerate(d.contact):
            a, b = int(c.geom[0]), int(c.geom[1])
            x, y = self.bodies[a], self.bodies[b]
            if (
                a in self.guards
                or b in self.guards
                or (a in self.boards and c.pos[2] < self.boards[a])
                or (b in self.boards and c.pos[2] < self.boards[b])
            ):
                pair = (min(a, b), max(a, b))
                if pair not in self.active and pair not in current:
                    self.forbidden += 1
                    if len(self.events) < 64:
                        self.events.append(dict(time=d.time, geoms=list(pair)))
                current.add(pair)
            if x not in self.items and y not in self.items:
                continue
            support.update((x, y))
            # A sustained squeeze is not a strike. Test only the first contact step
            # and require the robot to move into the object, not the reverse.
            if (x and x not in self.items) or (y and y not in self.items):
                if self.number == 20 and c.efc_address >= 0:
                    robot, item = (y, x) if x in self.items else (x, y)
                    robot_pairs.add((robot, item))
                    if (robot, item) not in self.robot_pairs:
                        normal = c.frame[:3] if robot == x else -c.frame[:3]
                        speed = _point_velocity(m, d, robot, c.pos) @ normal
                        closing = speed - _point_velocity(m, d, item, c.pos) @ normal
                        if speed >= MIN_APPROACH and closing >= MIN_APPROACH:
                            self.strikes.add(self.items[item])
                            self.damage.add(self.items[item])
                continue
            key = (min(a, b), max(a, b))
            if key not in self.impulses and key not in impulses:
                # cvel still describes the pre-integration velocity of the free bodies.
                # A clamp can load a resting object against the table without an impact.
                closing = float((d.cvel[x, 3:] - d.cvel[y, 3:]) @ c.frame[:3])
                if closing < MIN_APPROACH:
                    impulses[key] = (d.time - IMPACT_WINDOW, 0.0)
                    continue
            start, total = impulses.get(key, self.impulses.get(key, (d.time, 0.0)))
            if d.time - start < IMPACT_WINDOW - 1e-9:
                mj.mj_contactForce(m, d, j, self.force)
                total += max(float(self.force[0]), 0.0) * m.opt.timestep
                self.peak = max(self.peak, total)
                # The impulse calibration is for 60 g cubes. For the heterogeneous
                # bedroom objects keep this measurement, but never score a bin tap.
                if self.number != 20 and total > MAX_IMPULSE:
                    self.damage.update(self.items[i] for i in (x, y) if i in self.items)
            impulses[key] = start, total
        self.active = current
        self.impulses = impulses
        self.robot_pairs = robot_pairs
        for i, name in self.items.items():
            pos = d.xpos[i]
            z = float(pos[2])
            if i in self.protected:
                shift = math.dist(pos, self.start[i])
                self.max_shift = max(self.max_shift, shift)
                if shift > MAX_SHIFT or d.xmat[i, 8] < 0.96:
                    self.damage.add(name)
            if i in support:
                self.unsupported.pop(i, None)
            else:
                top = max(z, self.unsupported.get(i, z))
                self.unsupported[i] = top
                if top - z > MAX_DROP:
                    self.dropped.add(name)
                    self.damage.add(name)
            if len(contacts.get(name, ())) == 2:
                if self.number == 17 and name == "red1" and name not in self.grasped:
                    from .constrained import BUFFER, REST

                    blue = d.xpos[m.body("blue1").id]
                    self.ordered = bool(
                        "blue1" in self.grasped
                        and abs(blue[2] - REST) < 0.004
                        and all(abs(blue[j] - BUFFER[j]) <= 0.05 for j in (0, 1))
                    )
                self.grasped.add(name)
                self.lifts[name] = max(self.lifts[name], z - float(self.start[i][2]))

    def snapshot(self, d: mj.MjData, site: int) -> dict[str, Any]:
        sample = dict(
            number=self.number,
            seed=self.seed,
            forbidden_contacts=self.forbidden,
            clearance_m=min(math.dist(d.site_xpos[site], d.xpos[i]) for i in self.items),
            ordered=self.ordered,
            hits=list(self.events),
            damaged=sorted(self.damage),
            drops=sorted(self.dropped),
            protected_shift_m=self.max_shift,
            peak_impulse_ns=self.peak,
            grasped=sorted(self.grasped),
            lifts=self.lifts.copy(),
        )
        if self.number == 20:
            sample["robot_strikes"] = sorted(self.strikes)
            sample["bounds"] = {name: _bounds(d, parts) for name, parts in self.parts.items()}
        else:
            # Missions 11 to 19 use centered cubes with 50 mm sides.
            sample["extents"] = {
                name: (0.025 * np.abs(d.xmat[i].reshape(3, 3)).sum(axis=1)).tolist()
                for i, name in self.items.items()
            }
        return sample
