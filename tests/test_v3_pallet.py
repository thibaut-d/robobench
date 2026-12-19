"""Forbidden loads must be remembered even when the pallet remains empty."""

import pytest

from robobench.mj.assets import verified
from robobench.v3 import pallet
from robobench.v3.runtime import Rig


@pytest.mark.mujoco
def test_fragile_carton_cannot_support_another_load():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    rig = Rig(26, 42)
    try:
        assert not rig.verdict()["violation"]
        key = pallet.FIRST[0]
        x, y, z = rig.initial[key]
        pallet._transfer(rig, pallet.SECOND[0], x, y, z + pallet.DIM[key][2] / 2)
        rig.wait(0.25)
        result = rig.verdict()
        assert rig.collisions == 0
        assert result["violation"] and not result["loaded"] and not result["success"]
    finally:
        rig.close()
