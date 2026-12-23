"""Isolated fixture tests. No API credentials, providers or models."""

import json
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path

import numpy as np
import pytest

from robobench.api import catalog
from robobench.ipc import Client, RobotError
from robobench.mj.assets import verified
from robobench.softbench import SCENE
from robobench.softbench.record import Trace
from robobench.softbench.reference import holding_force
from robobench.softbench.runtime import Rig
from robobench.softbench.scene import SOURCE, TOP, YOUNG, Y
from robobench.softbench.tools import ForceRobot, check, tools


@pytest.fixture
def assets():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))


def test_bounds_and_isolation():
    old = next(t for t in catalog("C") if t["name"] == "close_gripper")
    assert old["parameters"]["properties"] == {}
    assert not {"rotate", "move_forward", "get_lidar", "get_point_in_robot_frame"} & {
        t["name"] for t in tools("A")
    }
    for bad in (None, False, 0, -1, 0.19, 5.01, "1", float("inf"), float("nan")):
        with pytest.raises(ValueError):
            check("close_gripper", {"force": bad}, "A")
    for args in ({}, {"force": 1, "id": 2}):
        with pytest.raises(ValueError):
            check("close_gripper", args, "C")
    with pytest.raises(ValueError):
        check("get_gripper_force", {"id": 0}, "B")
    for f in (0.2, 1.25, 5):
        check("close_gripper", {"force": f}, "A")
    assert 1.5 <= holding_force(57) < holding_force(60) < holding_force(61.7) <= 4.4


@pytest.mark.mujoco
def test_feedback_unload_and_recovery(assets):
    with closing(Rig()) as rig:
        assert rig.m.nflex == len(set(YOUNG)) == 5
        rec = Trace(rig)
        bot = rig.robot
        assert bot.get_gripper_width()["width_mm"] == pytest.approx(85, abs=0.5)
        with pytest.raises(InterruptedError):
            rig.execute("close_gripper", {"force": 1}, lambda: True)
        assert not rig.target
        rig.move(SOURCE, Y[0], 1.015)
        rig.move(SOURCE, Y[0], TOP + 0.032)
        bot.close_gripper(1.25)
        low = bot.get_gripper_width()["width_mm"]
        assert 0.98 < bot.get_gripper_force()["filtered_n"] < 1.38
        bot.close_gripper(2.0)
        assert bot.get_gripper_width()["width_mm"] < low
        assert bot.get_gripper_force()["filtered_n"] == pytest.approx(2, rel=0.08)
        assert rec.width()[0] < 0.95 * rec.rest[0]
        rig.move(SOURCE, Y[0], TOP + 0.17)
        assert rig.vertices[0, :, 2].min() > TOP + 0.09
        assert rig.snapshot()["bilateral"] == ["0"]
        rig.move(SOURCE, Y[0], TOP + 0.038)
        bot.open_gripper()
        assert rec.width()[0] == pytest.approx(rec.rest[0], rel=0.02)
        assert not rig.collisions and not rig.contacts
        assert bot.get_gripper_force()["mean_n"] == 0 and not rig.target
        assert not np.any(rig.d.warning.number)


@pytest.mark.mujoco
@pytest.mark.parametrize("scene", [SCENE, "grip-fragile", "grip-rank", "grip-tray"])
def test_server_enforces_level_and_sensor_boundary(assets, tmp_path, scene):
    with subprocess.Popen(
        [
            sys.executable,
            "-m",
            "robobench.cli",
            "sim",
            "--scene",
            scene,
            "--port",
            "0",
            "--level",
            "A",
            "--runs",
            str(tmp_path),
            "--headless",
        ],
        stdout=subprocess.PIPE,
        text=True,
    ) as proc:
        try:
            folder = Path(proc.stdout.readline().strip())
            assert folder.parent.resolve() == tmp_path.resolve()
            ready = folder / "ready.json"
            deadline = time.monotonic() + 60
            while not ready.exists():
                assert proc.poll() is None and time.monotonic() < deadline
                time.sleep(0.1)
            c = Client(json.loads(ready.read_bytes())["port"])
            robot = ForceRobot(c, "A")
            for name, args in [
                ("close_gripper", {"force": 7}),
                ("get_lidar", {}),
                ("rotate", {"angle": 1}),
            ]:
                with pytest.raises(RobotError, match="INVALID"):
                    c.call(name, args)
            assert set(robot.get_gripper_force()) == {
                "mean_n",
                "left_n",
                "right_n",
                "filtered_n",
                "target_n",
            }
            ft = robot.get_wrist_force_torque()
            assert len(ft["force_n"]) == len(ft["torque_nm"]) == 3
            assert np.linalg.norm(ft["force_n"]) > 1
            reply = json.dumps(robot.get_robot_state())
            assert not any(
                token in reply for token in ("young", "compression", "objects", "centres", "sample")
            )
            if scene == "grip-fragile":
                # Exercise the actual IPC path with the fixed workcell coordinates.
                def move(x, z):
                    robot.move_arm(x, 0.0, z, [0.0, 0.0, 1.0, 0.0], "robot")

                move(SOURCE, 1.015)
                move(SOURCE, TOP + 0.032)
                robot.close_gripper(1.25)
                move(SOURCE, 0.965)
                move(0.546, 0.965)
                move(0.546, TOP + 0.038)
                robot.open_gripper()
                move(0.546, 1.0)
                robot.move_arm_to_pose("stow")
            robot.stop()
        finally:
            for file in tmp_path.glob("*/config.json"):
                file.with_name("end").touch()
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.terminate()
                raise
        assert proc.returncode == 0
        if scene != SCENE:
            verdict = json.loads((folder / "verdict.json").read_bytes())
            assert verdict["success"] == (scene == "grip-fragile"), verdict
            assert (folder / "measurements.jsonl").is_file()
