"""Physical checks on the twin-ram cell. No controller can set quality by declaration."""

from contextlib import closing

import mujoco as mj
import numpy as np
import pytest

from robobench.mj.assets import verified
from robobench.v4 import rollers
from robobench.v4.runtime import Rig


@pytest.mark.mujoco
@pytest.mark.parametrize("seed", [42, 43])
def test_roller_cell_has_real_clearance_and_independent_parts(seed):
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    with closing(Rig(28, seed)) as r:
        assert not r.verdict()["success"]
        assert len(r.items) == 20
        for item in r.items:
            joint = r.m.body(item).jntadr[0]
            assert r.m.jnt_type[joint] == mj.mjtJoint.mjJNT_FREE
        for key in rollers.EXTRAS:
            assert r.m.joint(key).type[0] == mj.mjtJoint.mjJNT_SLIDE
            assert r.m.actuator(key).trnid[0] == r.m.joint(key).id
        assert np.allclose(r.m.geom("order").rgba[:3], rollers.COLOR["A"])
        assert np.allclose(r.m.geom("quality").rgba[:3], rollers.DARK)
        assert not r.extra["active"]
        assert not r.extra["batches"]
        # The sleeve on one B cartridge protrudes by 6 mm beyond the nominal shoulder.
        side = "right" if seed == 42 else "left"

        def width(uid):
            body = r.m.body(side + uid)
            indices = np.flatnonzero((r.m.geom_bodyid == body.id) & (r.m.geom_contype != 0))
            extents = r.m.geom_size[indices, 0]
            x = r.m.geom_pos[indices, 0]
            return (x + extents).max() - (x - extents).min()

        assert width("B0") - width("B1") == pytest.approx(0.006)
        assert not r.collisions
