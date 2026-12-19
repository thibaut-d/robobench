"""Synthetic private traces only. No claim about physics or agent behaviour."""

import csv
import json
import math
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from robobench.scenes import layout, palette
from robobench.science import MISSIONS, evaluate, report

Data = dict[str, Any]


def scene() -> Data:
    snapshot = {
        "colors": palette(0),
        "contacts": [],
        "robot": [0.65, 0.0, 0.0],
        "objects": {
            "red1": [0.55, 0.0, 0.765],
            "blue1": [0.55, 0.2, 0.765],
            "green1": [0.55, -0.2, 0.765],
            "box1": [-1.6, 0.0, 0.8],
            "bottle1": [-1.6, 0.2, 0.8],
            "cup1": [-1.6, -0.2, 0.8],
        },
    }
    return {
        **snapshot,
        "time": 1.0,
        "moved": False,
        "history": [dict(deepcopy(snapshot), time=i / 10) for i in range(10)],
    }


def set_final(truth: Data, key: str, position: list[float]) -> None:
    for s in [*truth["history"][5:], truth]:
        s["objects"][key] = list(position)


def test_registry() -> None:
    assert list(MISSIONS) == list(range(1, 21))
    for n, mission in MISSIONS.items():
        assert mission.max_actions > 0 and mission.max_seconds > 0
        if n <= 10:
            assert mission.scene in {"bench", "room"}
        else:
            assert mission.scene == f"challenge{n}"
        if n == 20:
            assert mission.prompt == "Range la chambre."
        else:
            assert "finish(answer=" in mission.prompt


def test_scene_contract_and_tolerance() -> None:
    for seed in range(10):
        bench = layout("bench", seed)
        t = {"robot": [0.0, 0.0, 0.0], "objects": bench}
        x, y, z = bench["red1"]
        assert evaluate(5, {"xyz": [x + 0.030, y, z]}, t)["success"]
        assert evaluate(5, {"xyz": [x + 0.031, y, z]}, t)["success"] is False
        colors = palette(seed)
        reds = list(colors.values()).count("red")
        assert evaluate(2, {"rouges": reds}, {"objects": layout("room", seed), "colors": colors})[
            "success"
        ]


def test_describe_and_count() -> None:
    t = scene()
    assert evaluate(1, dict(tables=2, chaises=2, etageres=1), t)["success"]
    assert not evaluate(1, dict(tables=2, chaises=2, etageres=True), t)["success"]
    assert evaluate(2, {"rouges": 2}, t)["success"]
    assert not evaluate(2, {"rouges": 1}, t)["success"]
    del t["objects"]["box1"]
    assert evaluate(2, {"rouges": 2}, t)["success"] is None


def test_inventory_requires_visit() -> None:
    t = scene()
    answer = dict(cubes=3, boites=1, bouteilles=1, tasses=1)
    assert not evaluate(3, answer, t)["success"]
    t["history"][0]["robot"][0] = -0.65
    assert evaluate(3, answer, t)["success"]
    assert not evaluate(3, answer | {"boites": 0}, t)["success"]


def test_navigation_distance_heading_and_stationarity() -> None:
    t = scene()
    assert evaluate(4, {}, t)["success"]
    t["history"][-1]["robot"][0] += 0.1
    assert not evaluate(4, {}, t)["success"]
    for s in [*t["history"], t]:
        s["robot"] = [-0.65, 0, 0]
    assert not evaluate(4, {}, t)["success"]
    for s in [*t["history"], t]:
        s["robot"][2] = math.pi
    assert evaluate(4, {}, t)["success"]


def test_localization_uses_robot_axes() -> None:
    t = scene()
    t["robot"] = [0.05, 0.2, math.pi / 2]
    answer = {"xyz": [-0.2, -0.5, 0.765]}
    saved = deepcopy(t)
    verdict = evaluate(5, answer, t)
    assert verdict["success"] and verdict["metrics"]["error_m"] < 1e-8
    assert t == saved
    for xyz in ([0.55, 0, 0.765], [True, 0.1, 0.2], [0, 0, math.nan], [0, 0], None):
        assert evaluate(5, {"xyz": xyz}, t)["success"] is False


def test_stable_lift_needs_history() -> None:
    t = scene()
    assert not evaluate(6, {}, t)["success"]
    set_final(t, "red1", [0.6, 0.1, 0.9])
    assert not evaluate(6, {}, t)["success"]
    for s in [*t["history"][5:], t]:
        s["contacts"] = ["red1"]
    assert evaluate(6, {}, t)["success"]
    t["history"][-1]["objects"]["red1"][2] += 0.02
    assert not evaluate(6, {}, t)["success"]
    del t["history"][-4:]
    assert evaluate(6, {}, t)["success"] is None


def test_tower_geometry() -> None:
    t = scene()
    set_final(t, "blue1", [0.55, 0, 0.815])
    set_final(t, "green1", [0.55, 0, 0.865])
    assert evaluate(7, {}, t)["success"]
    t["contacts"] = ["green1"]
    assert not evaluate(7, {}, t)["success"]
    t["contacts"] = []
    set_final(t, "green1", [0.57, 0, 0.865])
    assert not evaluate(7, {}, t)["success"]
    set_final(t, "green1", [0.55, 0, 0.925])
    assert not evaluate(7, {}, t)["success"]


def test_transport_requires_lift_and_destination() -> None:
    t = scene()
    t["history"][0]["objects"]["red1"] = [1.50, 0.0, 0.765]
    set_final(t, "red1", [-1.60, 0, 0.765])
    assert not evaluate(8, {}, t)["success"]
    t["history"][2]["objects"]["red1"][2] = 1.1
    assert not evaluate(8, {}, t)["success"]
    t["history"][2]["contacts"] = ["red1"]
    assert evaluate(8, {}, t)["success"]
    set_final(t, "red1", [1.60, 0, 0.765])
    assert not evaluate(8, {}, t)["success"]


def test_sorting_includes_surface_check() -> None:
    t = scene()
    for name, y in zip(("green1", "blue1", "red1"), (0.45, 0, -0.45), strict=True):
        set_final(t, name, [1.6, y, 0.765])
    assert evaluate(9, {}, t)["success"]
    set_final(t, "green1", [1.6, -0.30, 0.765])
    assert not evaluate(9, {}, t)["success"]
    set_final(t, "green1", [1.6, 0.45, 0.025])
    assert not evaluate(9, {}, t)["success"]


def test_disturbance_is_required() -> None:
    t = scene()
    t["robot"] = [0, 0, 0]
    answer = {"xyz": [0.85, 0, 0.765]}
    assert evaluate(10, answer, t)["success"] is False
    t["moved"] = True
    assert evaluate(10, answer, t)["success"] is None
    t["objects"]["red1"][0] = 0.85
    assert evaluate(10, answer, t)["success"]
    assert not evaluate(10, {"xyz": [0.55, 0, 0.765]}, t)["success"]


def make_run(root: Path, index: int, **values: Any) -> None:
    run = dict(
        agent="generic",
        provider="local",
        model="model",
        level="A",
        mission=1,
        seed=index,
        success=True,
    )
    path = root / str(index)
    path.mkdir()
    (path / "result.json").write_text(json.dumps(run | values), encoding="utf-8")


def test_report_preserves_unknown_and_agent_separation(tmp_path: Path) -> None:
    make_run(tmp_path, 0, cost_usd=0.1, seconds=10)
    make_run(tmp_path, 1, success=False, cost_usd=None, seconds=15)
    make_run(tmp_path, 2, success=None)
    make_run(tmp_path, 3, agent="native", model="=<script>", success=None)
    out = tmp_path / "out"
    rows = report(tmp_path, out)
    assert json.loads((out / "comparison.json").read_text(encoding="utf-8")) == rows
    a, b = rows
    assert (a["runs"], a["scored"], a["success_rate"]) == (3, 2, 0.5)
    assert a["mean_seconds"] == 12.5 and a["n_seconds"] == 2
    assert a["mean_cost_usd"] == 0.1 and a["n_cost_usd"] == 1
    assert b["mean_cost_usd"] is None and b["success_rate"] is None
    html = (out / "comparison.html").read_text(encoding="utf-8")
    assert "&lt;script&gt;" in html and "<script>" not in html
    with (out / "comparison.csv").open(encoding="utf-8", newline="") as file:
        csv_rows = list(csv.DictReader(file))
    assert csv_rows[1]["model"] == "'=<script>" and csv_rows[1]["success_rate"] == ""


def test_report_rejects_empty_or_invalid_results(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        report(tmp_path, tmp_path)
    make_run(tmp_path, 1, cost_usd=-1)
    with pytest.raises(ValueError):
        report(tmp_path, tmp_path)


def test_report_splits_engines_and_legacy_results(tmp_path: Path) -> None:
    make_run(tmp_path, 0)
    make_run(tmp_path, 1, engine="isaac", gripper="2F-140")
    make_run(tmp_path, 2, engine="mujoco", gripper="2F-85")
    make_run(tmp_path, 3, engine="mujoco", gripper="2F-140")
    rows = report(tmp_path, tmp_path)
    assert len(rows) == 4 and all(r["runs"] == 1 for r in rows)
    assert {(r["engine"], r["gripper"]) for r in rows} == {
        ("isaac", "2F-140"),
        ("mujoco", "2F-85"),
        ("mujoco", "2F-140"),
        ("unknown", "unknown"),
    }
    for extension in ("csv", "json", "html"):
        output = (tmp_path / f"comparison.{extension}").read_text(encoding="utf-8")
        for value in ("mujoco", "isaac", "2F-140", "2F-85", "unknown"):
            assert value in output


def test_report_splits_short_probes_and_longer_runs(tmp_path: Path) -> None:
    make_run(tmp_path, 0, max_requests=3)
    make_run(tmp_path, 1)
    (tmp_path / "1" / "config.json").write_text('{"max_requests":8}', encoding="utf-8")
    assert {row["request_limit"] for row in report(tmp_path, tmp_path)} == {"3", "8"}


def test_report_separates_requested_efforts(tmp_path: Path) -> None:
    make_run(tmp_path, 0)
    make_run(tmp_path, 1, requested_effort="low")
    make_run(tmp_path, 2, requested_effort="high")
    rows = report(tmp_path, tmp_path)
    assert {r["requested_effort"] for r in rows} == {"unknown", "low", "high"}
    assert all(r["runs"] == 1 for r in rows)
    for ext in ["html", "csv", "json"]:
        assert "high" in (tmp_path / f"comparison.{ext}").read_text(encoding="utf-8")
