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

    @property
    def robot(self) -> Robot:
        return Robot(self)

    def face(self, yaw: float) -> None:
        delta = (yaw - self.snapshot()["robot"][2] + math.pi) % (2 * math.pi) - math.pi
        if abs(delta) > 0.006:
            self.robot.rotate(delta)

    def move(self, x: float, y: float, z: float) -> None:
        a, b, th = self.snapshot()["robot"]
        c, s = math.cos(th), math.sin(th)
        self.robot.move_arm(
            (x - a) * c + (y - b) * s, (y - b) * c - (x - a) * s, float(z), [0, 0, 1, 0], "robot"
        )

    def pick(self, key: str) -> None:
        x, y, z = self.snapshot()["objects"][key]
        if key == "mug":
            x -= 0.016
        # Height of the contact pads relative to the body frame.
        z += dict(
            car=0,
            remote=0.004,
            book=0.006,
            camera=0.006,
            shampoo=0.034,
            clock=0.019,
            mug=0.031,
            tea=0.018,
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
        assert self.snapshot()["bilateral"] == [key]

    def put(self, key: str, seed: int) -> None:
        assert self.snapshot()["bilateral"] == [key]
        x, y = destinations(20, seed)[key]
        height = HOUSEHOLD[key].dims[2] / 2
        offset = self.d.site_xpos[self.arm.site, 2] - self.snapshot()["objects"][key][2]
        self.move(x, y, 1.0)
        self.move(x, y, BOTTOM + height + offset + 0.004)
        self.robot.open_gripper()
        self.move(x, y, 1.0)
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
        self.back()
        self.pick("shampoo")
        self.deliver("shampoo", seed)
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
        self.face(math.pi)
        self.pick("tea")
        self.deliver("tea", seed)
        self.pick("mug")
        self.put("mug", seed)
        for key, distance in (("clock", 0.74), ("remote", 0.53)):
            self.back()
            self.face(-math.pi / 2)
            robot.move_forward(distance)
            self.pick(key)
            robot.move_arm_to_pose("stow")
            robot.move_backward(distance)
            self.face(math.pi)
            self.deliver(key, seed)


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
        for key in ("remote", "tea", "shampoo"):
            assert abs(bounds[key][0][2]) < 0.001
        assert abs(bounds["book"][1][2] - bounds["camera"][0][2]) < 0.001
    finally:
        rig.close()
