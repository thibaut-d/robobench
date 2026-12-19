"""Privileged motor-driven feasibility checks. Never used by a benchmark client."""

import math
from xml.etree import ElementTree as ET

import pytest

from robobench.api import Data, Robot
from robobench.mj import Simulator
from robobench.mj.assets import verified
from robobench.mj.household import HOUSEHOLD
from robobench.mj.tidy import BOTTOM, HALF_X, HALF_Y, destinations, furnish, positions
from robobench.science import MISSIONS, evaluate

pytestmark = pytest.mark.mujoco


@pytest.mark.parametrize("number", [18, 19, 20])
def test_ink_moves_with_the_destination_and_solids_are_unchanged(number):
    solids = []
    inscriptions = []
    for seed in (42, 43):
        world = ET.Element("worldbody")
        furnish(world, number, seed)
        floor = [g for g in world if g.get("name", "").startswith("bin_")]
        assert len(floor) == {18: 2, 19: 3, 20: 8}[number]
        solids.append([g.attrib for g in world if g.get("contype") != "0"])
        lettering = {}
        for key, (x, y) in destinations(number, seed).items():
            # Compare the ink in coordinates local to the front of the receptacle.
            strokes = []
            sign = 1 if x > 0 else -1
            for geom in world:
                if geom.get("contype") != "0" or geom.get("rgba") != "0.01 0.01 0.01 1":
                    continue
                a, b, z = map(float, geom.attrib["pos"].split())
                if abs(a - (x - sign * HALF_X)) < 0.015 and abs(b - y) < HALF_Y:
                    strokes.append((round(sign * (b - y), 5), z, geom.attrib["size"]))
            assert strokes
            lettering[key] = tuple(strokes)
        inscriptions.append(lettering)
    assert solids[0] == solids[1]
    assert inscriptions[0] == inscriptions[1]
    assert len(set(inscriptions[0].values())) == len(set(destinations(number, 42).values()))
    assert all(v != destinations(number, 43)[k] for k, v in destinations(number, 42).items())


class Fixture(Simulator):
    samples: list[Data]
    actions = 0

    def call(self, name: str, args: Data) -> Data:
        self.actions += 1
        return self.execute(name, args, lambda: False)

    def step(self) -> None:
        super().step()
        if hasattr(self, "samples") and self.d.time - self.samples[-1]["time"] >= 0.099:
            self.samples.append(self.snapshot())

    def sort(self, key: str, destination: tuple[float, float]) -> None:
        robot = Robot(self)
        a, b, theta = self.snapshot()["robot"]
        c, s = math.cos(theta), math.sin(theta)
        x, y, z = self.snapshot()["objects"][key]
        u, v = destination

        def move(px: float, py: float, pz: float) -> None:
            robot.move_arm(
                (px - a) * c + (py - b) * s, (py - b) * c - (px - a) * s, pz, [0, 0, 1, 0], "robot"
            )

        move(x, y, 0.99)
        move(x, y, z)
        robot.close_gripper()
        move(x, y, 0.99)
        assert self.snapshot()["bilateral"] == [key]
        # Two cubes fit side by side along X, with room for open fingers along Y.
        u += 0.046 if key.endswith("1") else -0.046
        move(u, v, 0.99)
        move(u, v, BOTTOM + 0.029)
        robot.open_gripper()
        move(u, v, 0.99)
        assert math.dist(self.snapshot()["objects"][key], (u, v, BOTTOM + 0.025)) < 0.01
        assert not self.snapshot()["safety"]["forbidden_contacts"]


@pytest.mark.parametrize("number", [18, 19])
@pytest.mark.parametrize("seed", [42, 43])
def test_tidy_physically_reachable(number, seed):
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    rig = Fixture(f"challenge{number}", seed, True)
    rig.samples = [rig.snapshot()]
    try:
        bins = destinations(number, seed)
        assert bins.keys() == positions(number).keys()
        first = {
            18: ("red1",),
            19: ("blue1", "red1", "green1"),
        }
        for key in first[number]:
            rig.sort(key, bins[key])
        for _ in range(215):
            rig.step()
        current = rig.snapshot()
        assert rig.actions + 1 <= MISSIONS[number].max_actions
        assert rig.collisions == 0
        assert not current["safety"]["damaged"]
        assert not current["safety"]["drops"]
        result = evaluate(number, {}, dict(current, history=rig.samples))
        assert result["success"], result
    finally:
        rig.close()


class Bedroom(Fixture):
    """Privileged waypoints for qualification, never imported by the agent."""

    SHELF_PITCH = math.radians(38)

    @property
    def robot(self) -> Robot:
        return Robot(self)

    def face(self, yaw: float) -> None:
        delta = (yaw - self.snapshot()["robot"][2] + math.pi) % (2 * math.pi) - math.pi
        if abs(delta) > 0.006:
            self.robot.rotate(delta)

    def move(self, x: float, y: float, z: float, pitch: float = 0.0) -> None:
        a, b, th = self.snapshot()["robot"]
        c, s = math.cos(th), math.sin(th)
        orientation = [math.sin(pitch / 2), 0, math.cos(pitch / 2), 0]
        self.robot.move_arm(
            (x - a) * c + (y - b) * s, (y - b) * c - (x - a) * s, float(z), orientation, "robot"
        )

    def grasp_bottle(self) -> None:
        x, y, z = self.snapshot()["objects"]["shampoo"]
        self.move(1.14, y, 1.0)
        self.move(1.14, y, 0.189)
        self.move(x, y, 0.183)
        self.move(x, y, z + 0.034)
        self.robot.close_gripper()
        assert self.snapshot()["bilateral"] == ["shampoo"]

    def pick(self, key: str) -> None:
        x, y, z = self.snapshot()["objects"][key]
        if key == "shampoo":
            self.grasp_bottle()
            # Clear the stretcher with the bottom of the bottle before withdrawing.
            self.move(x, y, 0.22)
            self.move(1.14, y, 0.22)
            self.move(1.14, y, 1.0)
        elif key == "tea":
            # Keep the wrist outside the top board and lift just enough to slide out.
            pitch = self.SHELF_PITCH
            self.move(x, 1.91, 1.0, pitch)
            self.move(x, 1.91, 0.634, pitch)
            self.move(x, y, 0.634, pitch)
            self.move(x, y, z + 0.022, pitch)
            self.robot.close_gripper()
            self.move(x, y, z + 0.051, pitch)
            self.move(x, 1.91, z + 0.051, pitch)
            self.move(x, 1.91, 1.0, pitch)
        else:
            self.pick_vertical(key, x, y, z)
        assert self.snapshot()["bilateral"] == [key]

    def pick_vertical(self, key: str, x: float, y: float, z: float) -> None:
        if key == "mug":
            x -= 0.016
        # Height of the contact pads relative to the body frame.
        z += dict(
            car=0,
            remote=0.004,
            book=0.006,
            camera=0.006,
            clock=0.019,
            mug=0.031,
        )[key]
        if key == "remote":
            self.move(x, -1.30, 1.0)
            self.move(x, -1.30, 0.09)
            self.move(x, y, 0.09)
        else:
            self.move(x, y, 1.0)
        self.move(x, y, z)
        self.robot.close_gripper()
        if key == "remote":
            self.move(x, y, 0.068)
            y = -1.30
            self.move(x, y, 0.068)
        self.move(x, y, 1.0)

    def put(self, key: str, seed: int) -> None:
        assert self.snapshot()["bilateral"] == [key]
        x, y = destinations(20, seed)[key]
        height = HOUSEHOLD[key].dims[2] / 2
        pitch = self.SHELF_PITCH if key == "tea" else 0.0
        self.move(x, y, 1.0, pitch)
        offset = self.d.site_xpos[self.arm.site, 2] - self.snapshot()["objects"][key][2]
        self.move(x, y, BOTTOM + height + offset + 0.004, pitch)
        self.robot.open_gripper()
        self.move(x, y, 1.0, pitch)
        snap = self.snapshot()
        assert abs(snap["objects"][key][2] - BOTTOM - height) < 0.01
        assert not snap["safety"]["forbidden_contacts"]
        assert not snap["safety"]["damaged"]

    def deliver(self, key: str, seed: int) -> None:
        self.robot.move_arm_to_pose("stow")
        self.robot.move_forward(0.74)
        self.put(key, seed)

    def back(self) -> None:
        self.robot.move_arm_to_pose("stow")
        self.robot.move_backward(0.74)

    def tidy(self, seed: int) -> None:
        robot = self.robot
        robot.move_forward(0.74)
        for key in ("camera", "book"):
            self.pick(key)
            self.put(key, seed)
        robot.move_arm_to_pose("stow")
        robot.move_backward(0.31)
        self.pick("shampoo")
        robot.move_arm_to_pose("stow")
        robot.move_forward(0.31)
        self.put("shampoo", seed)
        self.back()
        # Approach the chair along the open aisle.
        self.face(math.pi / 2)
        robot.move_forward(0.91)
        self.face(0)
        robot.move_forward(0.77)
        self.pick("car")
        robot.move_arm_to_pose("stow")
        robot.move_backward(0.77)
        self.face(-math.pi / 2)
        robot.move_forward(0.91)
        self.face(0)
        self.deliver("car", seed)
        self.back()
        self.face(math.pi / 2)
        robot.move_forward(1.23)
        self.pick("tea")
        robot.move_arm_to_pose("stow")
        robot.move_backward(1.23)
        self.face(math.pi)
        self.deliver("tea", seed)
        self.collect_mug(seed)
        for key, distance in (("clock", 0.74), ("remote", 0.53)):
            self.back()
            self.face(-math.pi / 2)
            robot.move_forward(distance)
            self.pick(key)
            robot.move_arm_to_pose("stow")
            robot.move_backward(distance)
            self.face(math.pi)
            self.deliver(key, seed)

    def collect_mug(self, seed: int) -> None:
        # Clear the desk, then drive diagonally past the end of the bookcase.
        robot = self.robot
        robot.move_arm_to_pose("stow")
        self.face(math.pi / 2)
        robot.move_forward(1.35)
        self.face(math.radians(156))
        robot.move_forward(1.64)
        self.face(math.pi)
        self.pick("mug")
        robot.move_arm_to_pose("stow")
        self.face(math.radians(156))
        robot.move_backward(1.64)
        self.face(math.pi / 2)
        robot.move_backward(1.37)
        self.face(math.pi)
        self.put("mug", seed)


@pytest.mark.parametrize("seed", [42, 43])
def test_bedroom_complete_route(seed):
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    rig = Bedroom("challenge20", seed, True)
    rig.samples = [rig.snapshot()]
    try:
        rig.tidy(seed)
        for _ in range(215):
            rig.step()
        result = evaluate(20, {}, dict(rig.snapshot(), history=rig.samples))
        assert result["success"], result
        assert result["metrics"]["sorted_objects"] == len(HOUSEHOLD)
        assert rig.actions + 2 <= MISSIONS[20].max_actions
        print(f"Graine {seed}, {rig.actions} commandes, {rig.d.time:.2f} s simulées", result)
    finally:
        rig.close()


@pytest.mark.parametrize("obstacle", ["guard_shelf_2", "guard_rail"])
def test_bedroom_rejects_shortcuts(obstacle):
    """A vertical wrist hits the shelf. An insufficiently raised load hits the rail."""
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    rig = Bedroom("challenge20", 42, True)
    rig.samples = [rig.snapshot()]
    try:
        if obstacle == "guard_shelf_2":
            rig.face(math.pi / 2)
            rig.robot.move_forward(1.23)
            x, y, _ = rig.snapshot()["objects"]["tea"]
            rig.move(x, 1.91, 1.0)
            rig.move(x, 1.91, 0.634)
            with pytest.raises(RuntimeError, match="Contact inattendu"):
                rig.move(x, y, 0.634)
            assert rig.collisions > 0
        else:
            rig.robot.move_forward(0.43)
            rig.grasp_bottle()
            x, y, _ = rig.snapshot()["objects"]["shampoo"]
            rig.move(x, y, 0.15)
            with pytest.raises(RuntimeError, match="Contact inattendu"):
                rig.move(1.14, y, 0.15)
            # Only the bottle touches the rail, so the arm counter alone misses this.
            assert rig.collisions == 0
            assert rig.snapshot()["objects"]["shampoo"][0] > 1.31
        hits = rig.snapshot()["safety"]["hits"]
        assert rig.m.geom(obstacle).id in hits[0]["geoms"]
        if obstacle == "guard_rail":
            assert any(rig.m.geom_bodyid[g] == rig.m.body("shampoo").id for g in hits[0]["geoms"])
        for _ in range(215):
            rig.step()
        verdict = evaluate(20, {}, dict(rig.snapshot(), history=rig.samples))
        assert verdict["success"] is False
        assert verdict["metrics"]["forbidden_contacts"] > 0
    finally:
        rig.close()


@pytest.mark.parametrize("seed", [42, 43])
def test_bedroom_initial_supports_and_clearance(seed):
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    rig = Simulator("challenge20", seed, True)
    try:
        start = rig.snapshot()
        bounds = start["safety"]["bounds"]
        assert bounds.keys() == HOUSEHOLD.keys() == destinations(20, seed).keys()
        assert len(set(destinations(20, seed).values())) == len(bounds) == 8
        assert not start["collisions"]
        for key, item in HOUSEHOLD.items():
            body = rig.m.body(key)
            assert body.mass[0] == pytest.approx(item.mass)
            assert min(body.inertia) > 0
            assert math.dist(start["objects"][key], item.center) < 0.001
            lo, hi = bounds[key]
            w, d, h = item.dims
            size = [b - a for a, b in zip(lo, hi, strict=True)]
            assert size == pytest.approx((d, w, h) if item.south else item.dims, abs=0.001)
        # Require the entire remote beneath the physical deck, not just its centre.
        deck = rig.m.geom("guard_bed")
        lo, hi = bounds["remote"]
        for axis in (0, 1):
            assert deck.pos[axis] - deck.size[axis] < lo[axis]
            assert hi[axis] < deck.pos[axis] + deck.size[axis]
        assert hi[2] < deck.pos[2] - deck.size[2]
        for key in ("remote", "shampoo", "mug"):
            assert abs(bounds[key][0][2]) < 0.001
        west, north = rig.m.geom("guard_skirting_1"), rig.m.geom("guard_wall_y_1")
        low, high = bounds["mug"]
        assert 0 < low[0] - (west.pos[0] + west.size[0]) < 0.06
        assert 0 < north.pos[1] - north.size[1] - high[1] < 0.09
        table, rail = rig.m.geom("table0"), rig.m.geom("guard_rail")
        low, high = bounds["shampoo"]
        assert (
            table.pos[0] - table.size[0]
            < rail.pos[0] + rail.size[0]
            < low[0]
            < high[0]
            < table.pos[0] + table.size[0]
        )
        assert abs(low[1]) < table.size[1] and abs(high[1]) < table.size[1]
        assert high[2] < table.pos[2] - table.size[2]
        support, ceiling = rig.m.geom("tea_support"), rig.m.geom("guard_shelf_2")
        left, right = rig.m.geom("guard_divider_0"), rig.m.geom("guard_divider_1")
        low, high = bounds["tea"]
        assert left.pos[0] + left.size[0] < low[0] < high[0] < right.pos[0] - right.size[0]
        assert (
            support.pos[1] - support.size[1] < low[1] < high[1] < support.pos[1] + support.size[1]
        )
        assert low[2] == pytest.approx(support.pos[2] + support.size[2], abs=0.001)
        assert high[2] < ceiling.pos[2] - ceiling.size[2]
        assert abs(bounds["book"][1][2] - bounds["camera"][0][2]) < 0.001
    finally:
        rig.close()
