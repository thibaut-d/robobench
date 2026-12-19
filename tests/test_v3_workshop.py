"""The active order is a physical station constraint, independent of final counts."""

import pytest

from robobench.mj.assets import verified
from robobench.v3 import workshop
from robobench.v3.runtime import Rig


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
