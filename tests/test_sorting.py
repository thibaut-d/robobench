"""Tests of the local pilot and the independent destination evaluator."""

import threading
import time
from contextlib import closing

import numpy as np
import pytest

from robobench.api import catalog
from robobench.ipc import Client, Engine, RobotError, Server
from robobench.mj.assets import verified
from robobench.sorting import MISSION
from robobench.sorting.line import PHASE, PITCH, N, track
from robobench.sorting.runtime import Rig
from robobench.sorting.scene import BATCH, CONTROL, KEYS
from robobench.sorting.score import grade
from robobench.sorting.tools import SortingRobot, check, tools
from robobench.v43.catalog import CATALOG


@pytest.fixture
def assets():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))


def test_destinations_and_losses():
    dest = {k: p.stream for k, p in zip(KEYS, BATCH, strict=True)}
    assert len(dest) == 30 and 31 not in CATALOG
    assert not any(k in MISSION.prompt for k in dest)
    ok = grade(dest, 120, True)
    assert ok["success"] and ok["useful_per_minute"] == 11.5 and ok["control"] == 7
    assert not grade(dest, 120, False)["success"]
    assert not grade(dest, 120, True, collisions=1)["success"]
    assert not grade(dest, 120, True, handled=(KEYS[2],))["success"]
    assert grade({}, 0, False)["streams"]["PET"]["purity"] is None
    assert grade({}, 0, False)["useful_per_minute"] is None
    dest[KEYS[0]] = CONTROL
    dest[KEYS[2]] = "PET"
    dest[KEYS[1]] = "floor"
    bad = grade(dest, 120, True)
    assert bad["streams"]["PET"]["purity"] == pytest.approx(4 / 5)
    assert bad["streams"]["PET"]["recovery"] == pytest.approx(4 / 5)
    assert bad["misplaced"] == 1 and bad["losses"] == {"floor": 1, CONTROL: 1}
    assert not bad["success"] and bad["dropped"] == 1


def test_local_tools_and_track():
    assert not {"rotate", "get_lidar", "get_point_in_robot_frame"} & {t["name"] for t in tools("A")}
    assert {"get_lidar", "wait_belt", "set_belt_speed"} <= {t["name"] for t in tools("C")}
    assert "set_belt_speed" not in {t["name"] for t in catalog("C")}
    for bad in (-1, True, 0.201, float("nan"), float("inf"), "0"):
        with pytest.raises(ValueError):
            check("set_belt_speed", {"speed": bad}, "C")
    for args in ({"seconds": 11}, {"seconds": 0.009}, {"seconds": 1, "id": 2}, {}):
        with pytest.raises(ValueError):
            check("wait_belt", args, "B")
    np.testing.assert_allclose(track(PHASE + N * PITCH), track(PHASE), atol=1e-12)


@pytest.mark.mujoco
def test_clock_and_braking_ipc(assets):
    with closing(Rig()) as rig:
        engine = Engine(rig, "A", "pilot", validator=check)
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
                client = Client(server.server_address[1], token="pilot")
                bot = SortingRobot(client, "A")
                for name, args in [
                    ("move_forward", {"distance": 0.5}),
                    ("get_lidar", {}),
                    ("set_belt_speed", {"speed": 0.3}),
                ]:
                    with pytest.raises(RobotError, match="INVALID"):
                        client.call(name, args)
                bot.set_belt_speed(0.16)
                reply = bot.wait_belt(0.1)
                assert 0 < reply["belt"]["speed_m_s"] < 0.16 and not reply["complete"]
                assert all(k not in str(reply) for k in (*KEYS, "streams", "dest"))
                time.sleep(0.04)
                assert rig.frames == 10
                bot.stop()
                assert bot.get_robot_state()["belt"]["speed_m_s"] == 0
                assert not rig.verdict()["success"]
            finally:
                end.set()
                thread.join(10)
                server.shutdown()


@pytest.mark.mujoco
def test_pass_through(assets):
    with closing(Rig()) as r:
        robot = r.robot
        robot.set_belt_speed(0.2)
        robot.wait_belt(10)
        assert not r.complete
        robot.wait_belt(10)
        if not r.complete:
            robot.wait_belt(10)
        score = r.verdict()
        assert r.complete and not score["success"] and not score["useful"]
        assert score["remaining"] == 0 and score["losses"][CONTROL] == 23
        assert r.belt.speed == 0 and r.collisions == 0


def test_repeatable_scatter():
    from xml.etree import ElementTree as ET

    from robobench.sorting.reference import ROUTE
    from robobench.sorting.scene import scatter

    def layout(seed):
        world = ET.Element("worldbody")
        scatter(world, seed)
        return [(b.attrib["pos"], b.attrib["quat"]) for b in world]

    first = layout(42)
    assert first == layout(42) and first != layout(43)
    assert len(first) == len(BATCH) == len(set(first))
    assert sorted(ROUTE) == [i for i, p in enumerate(BATCH) if p.stream != CONTROL]
    assert all(
        ROUTE.index(a) < ROUTE.index(b)
        for a, b in ((3, 1), (9, 7), (12, 14), (19, 20), (21, 20), (25, 23), (25, 24))
    )


@pytest.mark.mujoco
def test_overlaps_survive_braking(assets):
    from robobench.sorting.line import Z
    from robobench.sorting.reference import pick_pose

    with closing(Rig()) as r:

        def verify():
            pairs = {
                frozenset((r.items[r.bodies[i]], r.items[r.bodies[j]]))
                for i, j in r.d.contact.geom
                if r.bodies[i] in r.items and r.bodies[j] in r.items
            }
            expected = {
                frozenset((KEYS[a], KEYS[b]))
                for a, b in ((3, 1), (9, 7), (12, 14), (19, 20), (21, 20), (25, 23), (25, 24))
            }
            assert expected <= pairs
            for i in (0, 4, 5, 8, 11, 12):
                assert abs(r.d.body(KEYS[i]).xmat[8]) < 0.02
            assert np.min(r.d.contact.dist) > -0.001
            assert 0.015 < r.d.body(KEYS[17]).xpos[2] + BATCH[17].height - Z < 0.017
            assert abs(pick_pose(r, 17)[3]) > 0.65

        verify()
        x, y, z, yaw = pick_pose(r, 0)
        r.robot.set_belt_speed(0.16)
        r.robot.wait_belt(1.0)
        r.robot.stop()
        r.robot.wait_belt(0.3)
        verify()
        assert pick_pose(r, 0) == pytest.approx((x, y - 0.16, z, yaw), abs=0.002)


@pytest.mark.mujoco
def test_grip_geometry(assets):
    from robobench.sorting.reference import pick_pose

    with closing(Rig()) as r:
        for i, offset in ((18, 0.021), (26, -0.009)):
            b = r.d.body(KEYS[i])
            x, y, z, yaw = pick_pose(r, i)
            rel = b.xmat.reshape(3, 3).T @ (np.array([x, y, z]) - b.xpos)
            assert rel == pytest.approx([offset, 0, BATCH[i].grip], abs=0.0002)
            assert np.dot([np.cos(yaw), np.sin(yaw)], b.xmat.reshape(3, 3)[:2, 0]) == pytest.approx(
                1.0, abs=1e-4
            )
        carrier = r.d.body(KEYS[20])
        for i, side in ((19, -1), (21, 1)):
            x, y, z, yaw = pick_pose(r, i)
            pos = carrier.xmat.reshape(3, 3).T @ (np.array([x, y, z]) - carrier.xpos)
            assert pos[1] * side == pytest.approx(0.054, abs=0.001)
            # Fingers must close parallel to the divider.
            assert (
                abs(np.dot([-np.sin(yaw), np.cos(yaw)], carrier.xmat.reshape(3, 3)[:2, 0])) > 0.999
            )
        assert r.d.body(KEYS[25]).xpos[2] > r.d.body(KEYS[24]).xpos[2] + 0.067


def test_replay_can_location_is_measured():
    from robobench.sorting.film import can_drop

    assert can_drop(np.array([0.847, 0.845, 0.82, 0.799, 0.789, 0.789, 0.91]), 5) == 3
    assert can_drop(np.array([0.847, 0.845, 0.84, 0.83, 0.789]), 3) is None
    assert can_drop(np.array([0.847, 0.789, 0.844, 0.847, 0.91]), 3) is None
