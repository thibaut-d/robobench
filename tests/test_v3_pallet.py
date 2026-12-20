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


@pytest.mark.mujoco
def test_loaded_shuttle_waits_for_clearance_then_brakes(monkeypatch):
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    rig = Rig(26, 42)
    try:
        move = rig.move
        checked = []

        def wait_below_trigger(x, y, z, *args):
            if len(rig.grasped) == 10 and not rig.contacts and z == 0.975:
                move(x, y, 0.920)
                rig.wait(0.65)
                assert pallet._loaded(rig)
                assert not rig.verdict()["loaded"]
                checked.append(True)
            move(x, y, z, *args)

        monkeypatch.setattr(rig, "move", wait_below_trigger)
        for keys, surface in ((pallet.SECOND, pallet.DECK), (pallet.FIRST, pallet.DECK + 0.05)):
            for i, key in enumerate(keys):
                pallet._transfer(rig, key, pallet.SLOTS[i], 0.0, surface)
        rig.wait(1.8)
        result = rig.verdict()
        assert checked == [True]
        assert not rig.collisions and result["loaded"] and result["braked"]
        assert not result["success"] and result["first_handled"] == 0
    finally:
        rig.close()
