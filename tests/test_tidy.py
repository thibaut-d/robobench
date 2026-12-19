"""Privileged motor-driven feasibility checks. Never used by a benchmark client."""

import math
from xml.etree import ElementTree as ET

import pytest

from robobench.api import Data, Robot
from robobench.mj import Simulator
from robobench.mj.assets import verified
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
        assert len(floor) == {18: 2, 19: 3, 20: 4}[number]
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
        shelf = key == "red2"

        def move(px: float, py: float, pz: float) -> None:
            robot.move_arm(
                (px - a) * c + (py - b) * s, (py - b) * c - (px - a) * s, pz, [0, 0, 1, 0], "robot"
            )

        offset = 0.010 if shelf else 0
        x += offset
        move(x, y, 0.99)
        move(x, y, z)
        robot.close_gripper()
        if shelf:
            move(x, y, z + 0.006)
            x += 0.055
            move(x, y, z + 0.006)
        move(x, y, 0.99)
        assert self.snapshot()["bilateral"] == [key]
        # Two cubes fit side by side along X, with room for open fingers along Y.
        u += 0.046 if key.endswith("1") else -0.046
        u += offset
        move(u, v, 0.99)
        move(u, v, BOTTOM + 0.029)
        robot.open_gripper()
        move(u, v, 0.99)
        assert math.dist(self.snapshot()["objects"][key], (u - offset, v, BOTTOM + 0.025)) < 0.01
        assert not self.snapshot()["safety"]["forbidden_contacts"]


@pytest.mark.parametrize("number", [18, 19, 20])
@pytest.mark.parametrize("seed", [42, 43])
def test_tidy_physically_reachable(number, seed):
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    rig = Fixture(f"challenge{number}", seed, True)
    rig.samples = [rig.snapshot()]
    robot = Robot(rig)
    try:
        bins = destinations(number, seed)
        assert bins.keys() == positions(number).keys()
        if number == 20:
            assert rig.m.geom("guard_bed").id >= 0
            robot.move_forward(0.74)
        first = {
            18: ("red1",),
            19: ("blue1", "red1", "green1"),
            20: ("blue1", "red1", "blue2", "red2"),
        }
        for key in first[number]:
            rig.sort(key, bins[key])
        if number == 20:
            robot.move_arm_to_pose("stow")
            robot.move_backward(0.74)
            robot.rotate(math.pi)
            robot.move_forward(0.74)
            for key in ["yellow1", "green1", "green2", "yellow2"]:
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
