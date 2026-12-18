"""Private qualification of an approach through a slot, outside the scored missions."""

import math
from xml.etree import ElementTree as ET

import pytest

from robobench.api import Data, Robot
from robobench.mj import Simulator, model
from robobench.mj.assets import verified

pytestmark = pytest.mark.mujoco


class SlotRig(Simulator):
    wall_hit = False

    def call(self, name: str, args: Data) -> Data:
        return self.execute(name, args, lambda: False)

    def _contacts(self) -> None:
        super()._contacts()
        for contact in self.d.contact:
            for index in contact.geom:
                if self.m.geom(index).name in ("wall_left", "wall_right"):
                    self.wall_hit = True


@pytest.fixture
def slot(monkeypatch):
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    populate = model.populate

    def scene(root, name, seed):
        populate(root, name, seed)
        for side, sign in (("left", 1), ("right", -1)):
            ET.SubElement(
                root.find("worldbody"),
                "geom",
                name="wall_" + side,
                type="box",
                size=".075 .007 .040",
                pos=f".522 {0.2075 + sign * 0.05} .78",
                rgba=".65 .68 .72 1",
            )

    monkeypatch.setattr(model, "populate", scene)
    rig = SlotRig("bench", 42, True)
    try:
        assert not rig.wall_hit and not rig.collisions
        yield rig
    finally:
        rig.close()


def test_straight_grasp_hits_wall(slot):
    robot = Robot(slot)
    robot.open_gripper()
    robot.move_arm(0.522, 0.2075, 0.98, [0, 0, 1, 0], "robot")
    with pytest.raises(RuntimeError, match="Contact inattendu"):
        robot.move_arm(0.522, 0.2075, 0.765, [0, 0, 1, 0], "robot")
    assert slot.wall_hit and slot.collisions > 0


def test_rotated_grasp_can_exit_and_release(slot):
    robot = Robot(slot)
    q = math.sqrt(0.5)

    def go(x, z):
        robot.move_arm(x, 0.2075, z, [0, q, q, 0], "robot")

    initial = slot.snapshot()["objects"]
    robot.open_gripper()
    go(0.522, 0.98)
    go(0.522, 0.765)
    robot.close_gripper()
    go(0.522, 0.98)
    assert slot.snapshot()["bilateral"] == ["red1"]
    go(0.76, 0.98)
    go(0.76, 0.769)
    robot.open_gripper()
    go(0.76, 0.98)
    for _ in range(100):
        slot.step()
    end = slot.snapshot()
    assert math.dist(end["objects"]["red1"], [0.76, 0.2075, 0.765]) < 0.01
    assert not slot.wall_hit and not slot.collisions and not slot.contacts
    for other in ("green1", "blue1"):
        assert math.dist(end["objects"][other], initial[other]) < 0.001
