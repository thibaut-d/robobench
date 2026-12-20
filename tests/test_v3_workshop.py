"""The active order is a physical station constraint, independent of final counts."""

import pytest

from robobench.mj.assets import verified
from robobench.v3 import workshop
from robobench.v3.runtime import Rig


@pytest.mark.mujoco
def test_symmetric_jig_rotated_half_a_turn(monkeypatch):
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    original = workshop.furnish

    def furnish(root, number, seed):
        names = original(root, number, seed)
        root.find("worldbody/body[@name='jigA']").set("quat", "0 0 0 1")
        return names

    monkeypatch.setattr(workshop, "furnish", furnish)
    rig = Rig(28)
    try:
        workshop._transfer(rig, "jigA", workshop.STATION, 0.0, workshop.TABLE)
        assert rig.d.body("jigA").xmat[0] < -0.996
        assert workshop._placed(rig, "jigA", workshop.STATION, 0.0, workshop.TABLE)
        assert not rig.collisions
    finally:
        rig.close()


@pytest.mark.mujoco
def test_out_of_order_workshop_batch():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    rig = Rig(28, 42)
    try:
        assert not rig.verdict()["violation"]
        workshop._transfer(rig, "jigB", workshop.STATION, 0.0, workshop.TABLE)
        x, y, z = rig.snapshot()["objects"]["jigB"]
        workshop._transfer(rig, "baseB0", x, y, z + workshop.HEIGHT["jig"])
        rig.wait(0.25)
        result = rig.verdict()
        assert rig.collisions == 0
        assert result["violation"] and not result["accepted"] and not result["success"]
    finally:
        rig.close()
