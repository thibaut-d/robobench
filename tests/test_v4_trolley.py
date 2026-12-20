"""An empty roll cage never departs. A crushed package is a persistent fault."""

from contextlib import closing

import pytest

from robobench.mj.assets import verified
from robobench.v4 import trolley
from robobench.v4.runtime import Rig


@pytest.mark.mujoco
def test_roll_cage_waits_and_rejects_load_on_fruit() -> None:
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    with closing(Rig(26, 42)) as rig:
        rig.wait(0.5)
        initial = rig.verdict()
        assert not initial["success"] and not initial["loaded"] and not initial["violation"]
        assert initial["distance_m"] == 0
        x, y, z = rig.initial["fruit0"]
        top = z + trolley.GOODS["fruit"][0][2] / 2
        trolley._transfer(rig, "water0", x, y, top)
        rig.wait(0.25)
        assert rig.verdict()["fragile_loaded"]
        u, v, _ = rig.initial["water0"]
        trolley._transfer(rig, "water0", u, v, trolley.BELT)
        result = rig.verdict()
        assert result["violation"] and not result["loaded"] and not result["success"]
        assert not rig.collisions
