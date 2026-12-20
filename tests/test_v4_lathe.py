"""Mechanical checks for the v4 turning cell, no model client."""

from contextlib import closing

import mujoco as mj
import pytest

from robobench.mj.assets import verified
from robobench.v4 import lathe
from robobench.v4.runtime import Rig


@pytest.mark.mujoco
@pytest.mark.parametrize("seed", [42, 43])
def test_lathe_requires_new_stock_and_real_clamping(seed):
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    with closing(Rig(21, seed)) as r:
        # A finished part in the open spindle is not a new order.
        assert len(r.items) == 9
        assert lathe._in_chuck(r, "ready")
        assert not lathe._clamped(r, "ready")
        assert not r.verdict()["success"]
        for b in r.items:
            assert r.m.jnt_type[r.m.body(b).jntadr[0]] == mj.mjtJoint.mjJNT_FREE

        # Bench-test the door and three jaw servos with the initial shaft.
        # The cycle is intentionally started without an insertion event.
        r.extra.update(phase="cycle", active="ready", last=r.elapsed)
        r.wait(1.95)
        assert r.d.joint("door").qpos[0] == pytest.approx(lathe.STROKE, abs=0.002)
        assert lathe._clamped(r, "ready")
        assert not r.verdict()["success"]
        r.wait(2.5)
        assert r.d.joint("door").qpos[0] == pytest.approx(0.0, abs=0.002)
        assert not lathe._clamped(r, "ready")
        assert not r.verdict()["success"]
