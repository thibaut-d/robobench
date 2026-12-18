"""Engine selection, process isolation and private trace handling."""

import json
import math
import os
import sys
from pathlib import Path

import pytest

from robobench import cli, launch, worker


def test_independent_interpreters(tmp_path: Path) -> None:
    exe = tmp_path / ("python.bat" if os.name == "nt" else "python.sh")
    exe.touch()
    assert launch.command(None, "mujoco") == [sys.executable, str(Path(worker.__file__))]
    assert launch.command(tmp_path, "isaac") == [str(exe), str(Path(worker.__file__))]
    with pytest.raises(ValueError):
        launch.command(None, "isaac")
    with pytest.raises(ValueError):
        launch.command(None, "unknown")


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        ([], "mujoco"),
        (["--engine", "mujoco"], "mujoco"),
        (["--engine", "isaac"], "isaac"),
        (["--isaac", "."], "isaac"),
    ],
)
def test_sim_selects_backend(monkeypatch, tmp_path, args, expected):
    monkeypatch.setattr(
        sys, "argv", ["robobench", "sim", "--runs", str(tmp_path), "--headless", *args]
    )
    monkeypatch.setenv("ISAAC_ROOT", str(tmp_path))
    captured = []
    monkeypatch.setattr(launch, "develop", lambda root, folder, cfg: captured.append((root, cfg)))
    cli.main()
    root, cfg = captured.pop()
    assert cfg["engine"] == expected and cfg["headless"]
    assert bool(root) == (expected == "isaac")


@pytest.mark.parametrize(
    "args",
    [
        ["sim", "--engine", "mujoco", "--isaac", "."],
        [
            "native",
            "--mission",
            "1",
            "--agent",
            "host",
            "--provider",
            "test",
            "--model",
            "test",
            "--engine",
            "isaac",
        ],
        ["bench", "--engine", "isaac"],
        ["tutorial"],
    ],
)
def test_cli_rejects_missing_or_inconsistent_isaac(monkeypatch, args):
    monkeypatch.delenv("ISAAC_ROOT", raising=False)
    monkeypatch.setattr(sys, "argv", ["robobench", *args])
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 2


def test_trace_records_disturbance_and_sample_intervals(tmp_path):
    trace = worker.Trace(tmp_path, dict(scene="room", seed=3))

    class SyntheticClock:
        now = 0.0

        def snapshot(self):
            return dict(time=self.now)

    clock = SyntheticClock()
    trace.sample(clock)
    assert not trace.path.exists()
    trace.sample(clock, True)
    clock.now = 0.05
    trace.sample(clock)
    trace.moved = True
    clock.now = 0.1
    trace.sample(clock)
    rows = [json.loads(s) for s in trace.path.read_text(encoding="utf-8").splitlines()]
    assert [(row["time"], row["moved"]) for row in rows] == [(0.0, False), (0.1, True)]


@pytest.mark.mujoco
def test_mujoco_private_disturbance(tmp_path: Path) -> None:
    from robobench.mj.assets import verified

    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))

    cfg = dict(
        **launch.hardware("mujoco"),
        experiment=True,
        port=0,
        scene="room",
        seed=42,
        headless=True,
        level="C",
        max_seconds=120,
        disturb_at=30,
    )
    with launch.session(None, tmp_path, cfg) as robot:
        for _ in range(30):
            assert "objects" not in robot.get_robot_state()
        assert len(robot.get_lidar()["ranges"]) == 180
    rows = [
        json.loads(line)
        for line in (tmp_path / "truth.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    start, end = rows[0], rows[-1]
    assert not start["moved"] and end["moved"]
    assert math.dist(start["objects"]["red1"], end["objects"]["red1"]) >= 0.05
    assert end["collisions"] == 0
