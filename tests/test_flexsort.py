"""Mixed load qualification. Commands use actual actuator contacts."""

import asyncio
import json
import sys
import threading
from contextlib import closing

import numpy as np
import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from robobench.flexsort import MISSION
from robobench.flexsort.record import fingerprint
from robobench.flexsort.reference import ROUTE, approach, pick_pose, tilt
from robobench.flexsort.runtime import Rig
from robobench.flexsort.scene import BATCH, KEYS, SOFT, SUPPORTS
from robobench.flexsort.score import grade
from robobench.flexsort.tools import Robot, check, tools
from robobench.ipc import Engine, Server
from robobench.mj.assets import verified
from robobench.softbench.reference import PROBE, holding_force
from robobench.sorting.record import fingerprint as original
from robobench.sorting.scene import BATCH as RIGID
from robobench.sorting.scene import CONTROL
from robobench.sorting.tools import tools as rigid_tools


def test_inventory():
    assert all(
        ROUTE.index(top) < ROUTE.index(bottom)
        for top, bottom in SUPPORTS.items()
        if bottom in ROUTE
    )
    assert BATCH[:30] == RIGID and len(KEYS) == len(set(KEYS)) == 33
    assert set(ROUTE) == {i for i, p in enumerate(BATCH) if p.stream != CONTROL}
    assert len(ROUTE) == 26 and not any(k in MISSION.prompt for k in KEYS)
    assert fingerprint(42) != original(42)
    dest = dict(zip(KEYS, [p.stream for p in BATCH], strict=True))
    assert grade(dest, 100, True)["streams"]["PLAST"]["correct"] == 9
    dest[SOFT[1]] = "PET"
    wrong = grade(dest, 100, True)
    assert not wrong["success"] and wrong["streams"]["PET"]["purity"] == pytest.approx(5 / 6)


def test_force_and_belt_share_schema():
    available = {t["name"]: t for t in tools("A")}
    assert len(available) == len(tools("A"))
    assert {
        "get_gripper_force",
        "get_wrist_force_torque",
        "get_gripper_width",
        "wait_belt",
        "set_belt_speed",
    } <= available.keys()
    assert (
        not {"rotate", "move_forward", "get_lidar", "get_point_in_robot_frame"} & available.keys()
    )
    assert available["close_gripper"]["parameters"]["required"] == []
    assert "get_gripper_force" not in {t["name"] for t in rigid_tools("C")}
    for bad in [True, 0.19, 5.01, float("nan"), "1.0"]:
        with pytest.raises(ValueError):
            check("close_gripper", {"force": bad}, "C")
    with pytest.raises(ValueError):
        check("set_belt_speed", {"speed": 0.21}, "B")
    with pytest.raises(ValueError):
        check("get_gripper_width", {"id": 1}, "C")
    check("close_gripper", {}, "A")
    check("close_gripper", {"force": 1.25}, "A")


@pytest.fixture
def station():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    with closing(Rig()) as rig:
        yield rig


@pytest.mark.mujoco
def test_oblique_contacts_persist_through_braking(station):
    r = station
    for pass_number in (0, 1):
        readings = []
        for j in SUPPORTS:
            evidence = r.supports(j)
            assert evidence["both"], evidence
            angle = evidence["angle_deg"]
            readings.append(angle)
            assert 10 < angle < 36
            x, y, z, yaw = pick_pose(r, j)
            pitch = tilt(r, j, yaw)
            # The actual approach axis must be normal to the slanted carton.
            normal = np.array(
                [-np.cos(yaw) * np.sin(pitch), -np.sin(yaw) * np.sin(pitch), np.cos(pitch)]
            )
            centre = r.d.body(KEYS[j]).xpos
            np.testing.assert_allclose(
                np.array([x, y, z]) - centre, BATCH[j].grip * normal, atol=0.0005
            )
        assert np.ptp(readings) > 12
        if not pass_number:
            r.robot.set_belt_speed(0.16)
            r.robot.wait_belt(1.3)
            r.robot.stop()
            assert r.belt.speed == 0 and r.belt.distance > 0.20


@pytest.mark.mujoco
def test_brake_and_grip(station):
    r = station
    bot = Robot(r, "A")
    assert r.m.nflex == 3
    assert np.allclose(r.rest, 0.06, atol=0.0005)
    assert all(
        r.m.body(r.bodies[g]).name.startswith("slat")
        for c in r.d.contact
        if max(c.flex) >= 0
        for g in c.geom
        if g >= 0
    )
    before = r.vertices.mean(axis=(1, 2, 3))
    bot.set_belt_speed(0.16)
    bot.wait_belt(3.25)
    bot.stop()
    reply = json.dumps(bot.get_robot_state())
    assert not any(token in reply for token in (*KEYS, "compression", "destination", "vertices"))
    assert r.belt.speed == 0 and r.belt.distance == pytest.approx(0.52, abs=0.001)
    now = r.vertices.mean(axis=(1, 2, 3))
    assert np.allclose(before[:, 1] - now[:, 1], r.belt.distance, atol=0.005)
    assert np.allclose(now[:, 2], 0.786, atol=0.002)
    x, y, z, yaw = pick_pose(r, 30)
    approach(r, x, y, 1.04, yaw)
    approach(r, x, y, z, yaw)
    bot.close_gripper(PROBE)
    f = holding_force(bot.get_gripper_width()["width_mm"])
    bot.close_gripper(f)
    approach(r, x, y, 1.04, yaw)
    assert bot.get_gripper_force()["filtered_n"] == pytest.approx(f, rel=0.15)
    assert r.snapshot()["bilateral"] == [SOFT[0]] and r.tracked == {SOFT[0]}
    assert 0.03 < r.held_peak[0] < 0.20
    assert r.vertices[0, ..., 2].min() > 0.92
    assert not r.collisions and not r.verdict()["success"]
    bot.open_gripper()
    assert not r.target and not r.loaded
    with pytest.raises(InterruptedError):
        r.execute("close_gripper", {"force": 1.2}, lambda: True)
    assert not r.target and not np.any(r.d.warning.number)


@pytest.mark.mujoco
def test_mixed_mcp(station):
    async def drive(port):
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "robobench.cli", "mcp", "--flexsort", "--level", "A", "--port", str(port)],
            env={"ROBOBENCH_TOKEN": "fixture"},
        )
        async with stdio_client(params) as pipes, ClientSession(*pipes) as session:
            await session.initialize()
            catalogue = {t.name for t in (await session.list_tools()).tools}
            assert catalogue == {t["name"] for t in tools("A")}
            for name, args in (
                ("close_gripper", {"force": 6}),
                ("set_belt_speed", {"speed": -1}),
            ):
                assert (await session.call_tool(name, args)).isError
            for name, args in (
                ("set_belt_speed", {"speed": 0.1}),
                ("wait_belt", {"seconds": 0.2}),
                ("get_gripper_force", {}),
                ("get_gripper_width", {}),
                ("stop", {}),
            ):
                result = await session.call_tool(name, args)
                assert not result.isError and result.structuredContent
                assert not any(k in str(result.structuredContent) for k in (*KEYS, "compression"))

    engine = Engine(station, "A", "fixture", validator=check)
    with Server(engine, 0) as server:
        server.start()
        end = threading.Event()

        def worker():
            while not end.wait(0.005):
                if engine.active or engine.stop:
                    engine.tick()

        thread = threading.Thread(target=worker)
        thread.start()
        try:
            asyncio.run(drive(server.server_address[1]))
            assert station.belt.distance > 0 and not station.belt.speed
        finally:
            end.set()
            thread.join(10)
            server.shutdown()
