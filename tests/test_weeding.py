"""Private development checks. Disturbances apply forces, never prescribed poses."""

import json
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from robobench.api import Robot
from robobench.ipc import Client, RobotError
from robobench.mj.assets import verified
from robobench.v5 import WEEDING, runtime
from robobench.v5.field import SURFACE, WEEDS, build
from robobench.v5.runtime import Rig
from robobench.v43.catalog import CATALOG


@pytest.fixture
def assets():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))


def test_pilot_separate_from_frozen_course():
    assert 30 not in CATALOG
    assert "fleur jaune" in WEEDING.prompt
    assert not any(token in WEEDING.prompt for token in ("six", "6", "weed0", "station"))


@pytest.mark.mujoco
def test_headless_pilot_exposes_only_public_observations(assets, tmp_path):
    with subprocess.Popen(
        [
            sys.executable,
            "-m",
            "robobench.cli",
            "sim",
            "--scene",
            WEEDING.scene,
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
            deadline = time.monotonic() + 40
            while not ready.exists():
                assert proc.poll() is None and time.monotonic() < deadline
                time.sleep(0.1)
            client = Client(json.loads(ready.read_bytes())["port"])
            robot = Robot(client, "A")
            for camera in ("mast", "wrist"):
                image = robot.observe(camera)
                assert set(image) == {"image", "height", "width"} and image["image"].startswith(
                    "iVBOR"
                )
            with pytest.raises(RobotError, match="INVALID"):
                client.call("get_lidar", {})
            assert "objects" not in robot.get_robot_state()
            robot.stop()
        finally:
            for run in tmp_path.glob("*/config.json"):
                run.with_name("end").touch()
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.terminate()
                raise
        assert proc.returncode == 0
        report = json.loads((folder / "development.json").read_bytes())
        assert not report["success"] and not report["extracted"]


@pytest.mark.mujoco
def test_reach_and_root_evidence(assets):
    with closing(Rig()) as r:
        assert len(r.crop_ids) == 34 and not r.verdict()["success"]
        assert not r.contacts and not r.damage and not r.incursion
        # The last plant is not reachable with a fixed base.
        x, y, _ = r.initial[WEEDS[-1]]
        with pytest.raises(ValueError, match="hors portée"):
            r.move(x, y, 0.19)
        b = r.m.body(WEEDS[0]).id
        # A partial lift meets physical resistance. There is still root below the surface.
        r.d.qfrc_applied[r.vertical[b]] = 1.0
        r.wait(0.1)
        assert r.initial[WEEDS[0]][2] < r.d.xpos[b, 2] < SURFACE
        assert r.d.xfrc_applied[b, 2] < 0 and not r.extracted
        # A stronger external pull launches the weed. No pad contact, no credit.
        r.d.qfrc_applied[r.vertical[b]] = 3.0
        r.wait(0.13)
        assert WEEDS[0] in r.released and not r.extracted and not r.verdict()["collected"]


@pytest.mark.mujoco
def test_fallen_weed_is_not_collected(assets):
    with closing(Rig()) as r:
        b = r.m.body(WEEDS[1]).id
        r.d.qfrc_applied[r.vertical[b]] = 3.0
        r.wait(0.09)
        r.d.qfrc_applied[r.vertical[b]] = 0.0
        r.d.xfrc_applied[b, 4] = 0.004
        r.wait(0.05)
        r.d.xfrc_applied[b, 4] = 0.0
        r.wait(0.65)
        assert abs(r.d.xmat[b, 8]) < 0.2
        assert not r.verdict()["collected"] and not r.verdict()["success"]


@pytest.mark.mujoco
def test_drive_into_bed_stops_and_records_support_incursion(assets):
    with closing(Rig()) as r:
        assert r.clearance > 0
        with pytest.raises(RuntimeError, match="Contact inattendu"):
            r.robot.move_forward(0.8)
        assert r.clearance < 0 and r.incursion and r.collisions


@pytest.mark.mujoco
def test_uprooted_lettuce_is_irreversible(assets):
    with closing(Rig()) as r:
        b = int(r.crop_array[0])
        r.d.xfrc_applied[b, 2] = 3.0
        r.wait(0.1)
        assert r.d.xpos[b, 2] > SURFACE
        r.d.xfrc_applied[b, 2] = 0
        r.wait(0.5)
        assert r.verdict()["damaged"] >= 1


@pytest.mark.mujoco
@pytest.mark.parametrize("mass,damage", [(0.012, False), (1.6, True)])
def test_graze_and_crush(assets, monkeypatch, mass, damage):
    def instrument(seed):
        root = build(seed)
        w = root.find("worldbody")
        crop = w.find("body[@name='crop0_0']")
        x, y, z = map(float, crop.get("pos").split())
        probe = ET.SubElement(w, "body", name="probe", pos=f"{x} {y} {z + 0.131}")
        ET.SubElement(probe, "joint", type="slide", axis="0 0 1")
        ET.SubElement(probe, "geom", type="sphere", size=".010", mass=str(mass))
        return root

    monkeypatch.setattr(runtime, "build", instrument)
    with closing(Rig()) as r:
        r.wait(0.15)
        assert r.m.body("crop0_0").id in r.rub
        assert bool(r.damage) == damage
        assert r.verdict()["brushed"] == int(not damage)
