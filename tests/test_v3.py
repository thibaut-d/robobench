"""Contract checks with generated records only, without invoking any model."""

import json
from dataclasses import asdict
from datetime import date
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from robobench.benchmark import score
from robobench.mj.assets import verified
from robobench.science.archive import SKILLS_V3, Archive, collect, scores
from robobench.science.missions import MISSIONS
from robobench.science.scorecard import render
from robobench.v3 import wall
from robobench.v3.catalog import CATALOG, MODULES, details
from robobench.v3.tiles import cells


def test_catalogue_and_version_boundary():
    assert tuple(CATALOG) == tuple(range(1, 30))
    assert tuple(MODULES) == (20, 21, 22, 24, 25, 26, 27, 28, 29)
    assert CATALOG[23] is MISSIONS[20]
    assert all(CATALOG[n] is MISSIONS[n] for n in range(1, 20))
    assert sorted(n for group in SKILLS_V3.values() for n in group) == list(CATALOG)
    assert details(24, 42, "mujoco", "v3")[1] != details(23, 42, "mujoco", "v3")[1]
    with pytest.raises(ValueError):
        details(24, 42, "isaac", "v3")


def test_cli_rejects_replaced_protocol(monkeypatch, tmp_path):
    import sys
    from unittest.mock import Mock

    from robobench import cli, codex_trial

    stub = Mock()
    monkeypatch.setattr(codex_trial, "run", stub)
    argv = [
        "robobench",
        "codex",
        "--mission",
        "29",
        "--model",
        "gpt-6.2-sol",
        "--effort",
        "low",
        "--seed",
        "42",
        "--runs",
        str(tmp_path),
        "--allow-remote",
    ]
    monkeypatch.setattr(sys, "argv", [*argv, "--version", "v3"])
    with pytest.raises(SystemExit):
        cli.main()
    stub.assert_not_called()
    monkeypatch.setattr(sys, "argv", argv)
    cli.main()
    assert stub.call_args.kwargs["version"] == "v4.3"


def test_wall_accepts_another_tiling_but_not_missing_or_tilted_cells():
    positions = np.array(
        [
            [wall.CENTER + (x - 2.5) * 0.05, 0, wall.BASE + (z + 0.5) * 0.05]
            for i in range(1, 10)
            for x, z in cells(1, i)
        ]
    )
    axes = np.tile(np.eye(3), (9, 1, 1))
    assert wall.alignment(positions, axes)[0]
    axes[0] = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])
    assert not wall.alignment(positions, axes)[0]
    axes[0] = np.eye(3)
    positions[-1] = positions[0]
    assert not wall.alignment(positions, axes)[0]


def test_safety_stop_wins_even_without_final_submission(tmp_path):
    _, meta = details(24, 42, "mujoco", "v3")
    (tmp_path / "truth.jsonl").write_text('{"time":0,"collisions":0}\n{"time":1,"collisions":0}\n')
    state = dict(**meta, mission=24, seed=42, answer=None, status="budget")
    record = dict(seed=42, mission=24, scene_sha256=meta["scene_sha256"])
    path = tmp_path / "verdict.json"
    path.write_text(json.dumps(dict(**record, verdict=dict(success=False, human_hit=True))))
    stopped = score(tmp_path, state)
    assert stopped["success"] is False and stopped["grading"]["points"] == 0
    path.write_text(json.dumps(dict(**record, verdict=dict(success=False, invalid=True))))
    invalid = score(tmp_path, state)
    assert invalid["success"] is None and invalid["grading"]["points"] is None
    with pytest.raises(ValueError):
        score(tmp_path, state | {"seed": 43})


@pytest.mark.parametrize("ok", [True, False])
def test_v3_native_summary_handles_both_verdicts(tmp_path, ok):
    from robobench.codex_trial import record_turn
    from robobench.journal import save

    _, meta = details(27, 42, "mujoco", "v3")
    (tmp_path / "truth.jsonl").write_text('{"time":0,"collisions":0}\n{"time":1,"collisions":0}\n')
    state = dict(**meta, mission=27, seed=42, answer={}, status="finished")
    save(tmp_path / "verdict.json", dict(**state, verdict=dict(success=ok)))
    result = score(tmp_path, state)
    assert result["success"] is ok
    save(tmp_path / "result.json", state | result)
    record_turn(tmp_path, b"")
    assert score(tmp_path, state | dict(answer=None, status="budget"))["reason"] == "budget"


def test_scoring_requires_full_v3_and_refuses_historical_runs(tmp_path):
    def archive():
        return collect([tmp_path], [42], 1, date(2026, 1, 1), "unknown", version="robobench-v3")

    for n in CATALOG:
        task, meta = details(n, 42, "mujoco", "v3")
        cfg = dict(
            **meta,
            engine="mujoco",
            gripper="2F-85",
            seed=42,
            level="C",
            engine_version="4.2.0",
            assets_revision="abc",
        )
        sim = dict(
            **cfg,
            experiment=True,
            scene=task.scene,
            max_seconds=task.max_seconds,
            disturb_at=30 if n == 10 else None,
        )
        folder = tmp_path / str(n)
        folder.mkdir()
        (folder / "config.json").write_text(
            json.dumps(dict(simulator=sim, task=asdict(task), tools=[], settings={}))
        )
        result = dict(
            **cfg,
            agent="generic",
            provider="synthetic",
            model="fixture",
            mission=n,
            success=n != 24,
            status="finished",
            seconds=3.0,
            actions=1,
            collisions=0,
            metrics=dict(damaged=0, human_hit=n == 24, collapses=0, private_trace="secret"),
        )
        (folder / "result.json").write_text(json.dumps(result))
        if n == 20:
            assert scores(archive())["score"] is None
            with pytest.raises(ValueError):
                collect([tmp_path], [42], 1, date(2026, 1, 1), "unknown", version="robobench-v2")
    bundle = archive()
    assert scores(bundle)["score"] == pytest.approx(2800 / 29)
    assert "secret" not in bundle.model_dump_json()
    assert len(scores(bundle)["axes"]) == 12
    ET.fromstring(render([bundle])["radar.svg"])
    wall_entry = next(e for e in bundle.entries if e.mission == 29)
    wall_entry.metrics["collapses"] = 1
    assert scores(bundle)["score"] == pytest.approx(2790 / 29)
    assert scores(bundle)["missions"]["29"]["rate"] == 100
    assert scores(bundle)["axes"]["Disposition"] == pytest.approx(290 / 3)
    wall_entry.metrics.pop("collapses")
    assert scores(bundle)["score"] is None and "radar.svg" not in render([bundle])
    data = json.loads(bundle.model_dump_json())
    entry = next(e for e in data["entries"] if e["mission"] == 24)
    entry["success"] = True
    with pytest.raises(ValueError):
        Archive.model_validate_json(json.dumps(data))


@pytest.mark.mujoco
def test_private_worker_no_model(tmp_path):
    from robobench.launch import session

    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    task, meta = details(25, 42, "mujoco", "v3")
    cfg = dict(
        **meta,
        scene=task.scene,
        seed=42,
        experiment=True,
        port=0,
        level="A",
        engine="mujoco",
        headless=True,
        max_seconds=60,
        record_poses=True,
    )
    with session(None, tmp_path, cfg) as robot:
        image = robot.observe("mast")
        assert "image" in image and not {"success", "objects", "contacts", "metrics"} & image.keys()
        (tmp_path / "answer.json").write_text('{"missing":{}}')
    result = score(tmp_path, dict(**meta, mission=25, seed=42, answer={}, status="finished"))
    assert not result["success"] and result["metrics"]["stock_report_correct"]
    assert (tmp_path / "poses.bin").stat().st_size > 0


@pytest.mark.mujoco
def test_free_wall_loses_credit_after_collapse():
    from robobench.v3.runtime import Rig

    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    r = Rig(29)
    try:
        assert not r.verdict()["success"]
        wall.reference(r)
        r.wait(5.15)
        assert r.verdict()["success"] and not r.verdict()["collapses"]
        b = r.m.body("L").id
        r.d.xfrc_applied[b, 1] = -8.0
        r.wait(0.05)
        r.d.xfrc_applied[b, 1] = 0.0
        r.wait(2)
        # A horizontal slip breaks alignment without toppling the wall.
        assert not r.verdict()["success"] and r.verdict()["collapses"] == 0
        assert r.verdict()["max_error_mm"] > 6
        r.d.xfrc_applied[b, 1] = -18.0
        r.wait(0.05)
        r.d.xfrc_applied[b, 1] = 0.0
        r.wait(2)
        assert not r.verdict()["success"] and r.verdict()["collapses"] == 1
        assert len(r.verdict()["episodes"][0]["pieces"]) >= 2
    finally:
        r.close()
