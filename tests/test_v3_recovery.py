"""Rebuild after a controlled disturbance. No pose edits or assisted grasp."""

import math
from contextlib import closing

import numpy as np
import pytest

from robobench.mj.arm import quaternion, rotation
from robobench.mj.assets import verified
from robobench.v3 import wall
from robobench.v3.runtime import Rig


@pytest.mark.mujoco
def test_recover_flat_bar_and_complete_wall():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    with closing(Rig(29)) as rig:
        wall.place(rig, 0)
        rig.wait(0.55)
        # A lateral disturbance knocks the standing bar off the plinth.
        bar = rig.d.body("I")
        force = rig.d.xfrc_applied[rig.m.body("I").id]
        force[1] = -2
        rig.wait(0.04)
        force[1] = 0
        rig.wait(1.7)
        assert rig.verdict()["collapses"] == 1 and abs(bar.xmat[4]) < 0.01
        assert not rig.verdict()["success"]

        def move(x, y, z, angle=0.0):
            ax, ay, _ = rig.snapshot()["robot"]
            turn = rotation(np.array([math.cos(angle / 2), math.sin(angle / 2), 0.0, 0.0]))
            q = quaternion(turn @ np.array([[0.0, -1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, -1.0]]))
            rig.robot.move_arm(float(x - ax), float(y - ay), float(z), q.tolist(), "robot")

        # Pick across the short edge, then roll the wrist in free space.
        x, y, z = bar.xpos.copy()
        move(x, y - 0.026, 0.85)
        move(x, y - 0.026, z + 0.004)
        rig.robot.close_gripper()
        move(x, y - 0.026, 0.72)
        assert rig.snapshot()["bilateral"] == ["I"]
        turn = math.pi / 2
        move(0.68, -0.16, 0.65, turn / 2)
        move(0.72, -0.06, 0.65, turn)
        for clearance in (0.03, 0.002):
            tip = rig.d.site_xpos[rig.arm.site].copy()
            move(*(tip - bar.xpos + wall.dest(0) + [0, 0, clearance]), turn)
        rig.robot.open_gripper()
        move(*(rig.d.site_xpos[rig.arm.site] + [0, -0.17, 0]), turn)
        rig.wait(0.6)
        assert rig.verdict()["cells"] == 4 and rig.verdict()["regrips"] == 1
        move(0.72, -0.22, 0.65, turn)
        move(0.68, -0.16, 0.65, turn / 2)
        move(0.65, -0.15, 0.87)
        for i in range(1, len(wall.ORDER)):
            wall.place(rig, i)
        rig.robot.move_arm_to_pose("stow")
        rig.wait(5.15)
        result = rig.verdict()
        assert result["success"] and result["collapses"] == 1, result
