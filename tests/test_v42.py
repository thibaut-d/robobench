"""Standard run, local scripted clients and regression tests. No API credentials."""

import json
import math
import time
from datetime import date
from itertools import product

import pytest

from robobench import benchmark
from robobench.mj.assets import verified
from robobench.native import Trial
from robobench.providers import Reply
from robobench.science import archive, reports, scorecard
from robobench.v4.grading import COUNTS, FIELDS, FLAGS
from robobench.v41 import catalog as previous
from robobench.v42 import catalog, grading


def test_standard_contract():
    assert set(catalog.CATALOG) == set(range(1, 30))
    for n, task in catalog.CATALOG.items():
        old = previous.CATALOG[n]
        assert (task.scene, task.max_actions, task.max_seconds) == (
            old.scene,
            old.max_actions,
            old.max_seconds,
        )
    assert (
        archive.protocol_id("robobench-v4.1")
        == "4a484fe9145650287739c2c9c003ae01db867fd6342e67487ecabd0329a4799e"
    )
    assert (
        archive.protocol_id("robobench-v3")
        == "9748fc993bb95476538f3d6cc0e259f67328e981d2cc6eaca291b40ad259ab96"
    )
    assert "première livraison" in catalog.CATALOG[26].prompt
    assert "3 cm" in catalog.CATALOG[28].prompt


def test_reference_reports_do_not_mix_versions_or_seeds(tmp_path):
    from robobench.v3.report import write

    record = dict(
        mission=21, seed=42, engine="mujoco", **catalog.details(21, 42, "mujoco", "v4.2")[1]
    )
    with pytest.raises(ValueError, match="Graines"):
        write(tmp_path, [record, record | dict(seed=43)])
    for bad in (dict(revision_sha256="0" * 64), dict(scene_sha256="0" * 64), dict(protocol="v4.1")):
        with pytest.raises(ValueError, match="Révision"):
            write(tmp_path, [record, record | bad])
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "n,flags,weight,total",
    [
        (25, ("priority_first", "stock_report_correct"), 1, 9),
        (26, ("loaded", "braked"), 2, 8),
        (28, ("isolated",), 1, 6),
    ],
)
def test_completion_and_points(n, flags, weight, total):
    key, count = COUNTS[n]
    metrics = dict.fromkeys(FIELDS[n] | grading.MEASUREMENTS, 0) | dict.fromkeys(FLAGS[n], False)
    if n == 25:
        metrics.update(upright=True, stable=True)
    for k in range(count + 1):
        for values in product([True, False], repeat=len(flags)):
            metrics.update(zip(flags, values, strict=True))
            metrics[key] = k
            fraction = min(0.95, (k + weight * sum(values)) / total)
            for collisions in (0, 1):
                metrics.update(
                    contact_episodes=collisions, extended_episodes=0, heavy_contacts=collisions
                )
                card = grading.grade(n, False, "finished", collisions, metrics)
                assert card["completion"] == round(fraction, 6)
                assert card["points"] == round(fraction * (100 - 17 * collisions), 6)
    del metrics[key]
    assert grading.grade(n, False, "finished", 1, metrics)["points"] is None


@pytest.mark.parametrize("n", [12, 16])
def test_neighbour_counted_once(n):
    metrics = dict(
        damaged=1,
        drops=0,
        protected_shift_m=0.006,
        forbidden_contacts=0,
        sorted_cubes=1,
        misplaced=0,
        released=True,
        drift_m=0,
        held_contact=True,
        lift_m=0.1,
    )
    assert grading.grade(n, False, "finished", 0, metrics)["major_penalty"] == 25


def test_privacy_and_veto():
    assert grading.grade(24, False, "abandoned", 1, dict(human_hit=True))["points"] == 0
    assert grading.grade(24, False, "finished", 0, dict(human_hit=False))["points"] is None


def test_full_archive_and_radar_require_every_grade():
    # Analytical fixture only. Every mission except the partial delivery is abandoned.
    setup = archive.Setup(
        agent="generic",
        provider="test",
        model="fixture",
        requested_effort="unknown",
        engine="mujoco",
        engine_version="test",
        gripper="2F-85",
        assets_revision="test",
        level="C",
        tools_sha256="0" * 64,
        prompt_sha256=None,
        max_requests=1,
        max_tokens=None,
        stream=None,
        protocol=None,
    )
    entries = []
    for n in catalog.CATALOG:
        metrics = {}
        if n == 24:
            metrics["human_hit"] = False
        if n == 26:
            metrics = dict.fromkeys(FIELDS[26] | grading.MEASUREMENTS, 0) | dict.fromkeys(
                FLAGS[26], False
            )
            metrics.update(loaded=True, braked=True, first_handled=0)
        entries.append(
            archive.EntryV3(
                protocol="v4.2",
                source_sha256=f"{n:064x}",
                mission=n,
                seed=42,
                success=False,
                status="finished" if n == 26 else "abandoned",
                actions=1,
                seconds=1.0,
                sim_seconds=1.0,
                wall_seconds=1.0,
                collisions=0,
                requests=1,
                input_tokens=None,
                output_tokens=None,
                cost_usd=None,
                metrics=metrics,
            )
        )
    series = archive.Archive(
        version="robobench-v4.2",
        campaign_date=date(2026, 12, 22),
        revision="unknown",
        protocol_sha256=archive.protocol_id("robobench-v4.2"),
        setup=setup,
        seeds=[42],
        repeat=1,
        entries=entries,
    )
    scores = archive.scores(series)
    assert scores["score"] == pytest.approx(50 / 29)
    assert scores["axes"]["Manutention"] == pytest.approx(50 / 3)
    assert "radar.svg" in scorecard.render([series])
    series.entries.pop()
    assert archive.scores(series)["score"] is None
    assert "radar.svg" not in scorecard.render([series])


@pytest.fixture
def assets():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))


@pytest.mark.mujoco
def test_generic_free_stops_and_provenance(tmp_path, assets):
    class Script:
        settings = {"local": True, "model": "scripted", "provider": "test"}
        count = 0

        def complete(self, messages, tools, *, timeout):
            self.count += 1
            if self.count == 1:
                assert messages[1]["content"] == catalog.CATALOG[10].prompt
                assert set(messages[1]) == {"role", "content", "image"}
            if self.count <= 29:
                return Reply("", [dict(id=str(self.count), name="stop", arguments={})])
            return Reply("", [dict(name="finish", arguments=dict(answer={}))])

    runs = tmp_path / "runs"
    folder = benchmark.experiment(None, runs, Script(), 10, 42, "C", 30, version="v4.2")
    path = folder / "result.json"
    run = json.loads(path.read_bytes())
    assert run["actions"] == 1 and run["requests"] == 30
    assert run["success"] is False and run["metrics"]["early_finish"]
    assert run["grading"]["rubric"] == "v4.2"
    series = archive.collect([runs], [42], 1, date(2026, 12, 22), "unknown", "robobench-v4.2")
    assert archive.scores(series)["score"] is None
    with pytest.raises(ValueError, match="une seule graine"):
        archive.collect([runs], [42, 43], 1, date(2026, 12, 22), "unknown", "robobench-v4.2")
    assert "v4.2" in scorecard.render([series])["README.md"]
    assert reports.report(runs, tmp_path / "out")
    run["grading"]["points"] = 99
    path.write_text(json.dumps(run), "utf8")
    with pytest.raises(ValueError, match="Note"):
        archive.trial(folder, "robobench-v4.2")
    with pytest.raises(ValueError, match="note"):
        reports.report(runs, tmp_path / "out")
    run["grading"]["points"] = 0
    run["revision_sha256"] = "0" * 64
    path.write_text(json.dumps(run), "utf8")
    with pytest.raises(ValueError, match="Révision"):
        archive.trial(folder, "robobench-v4.2")
    with pytest.raises(ValueError, match="Révision"):
        reports.report(runs, tmp_path / "out")


@pytest.mark.mujoco
def test_native_trigger_and_private_visibility(tmp_path, assets):
    t = Trial(None, tmp_path, 10, 42, "C", "audit", "scripted", "none", version="v4.2")
    try:
        response = t.call("begin", {})
        assert response["mission"] == catalog.CATALOG[10].prompt
        assert not {"moved", "visible", "objects", "contacts"} & response.keys()
        for _ in range(29):
            t.stop()
        assert t.state["actions"] == 1
        for _ in range(28):
            t.call("get_robot_state", {})
        t.call("observe", {"camera": "mast"})
        time.sleep(0.35)  # Let the live engine advance beyond the impulse.
        t.call("observe", {"camera": "mast"})
        t.call("finish", {"answer": {}})
    finally:
        t.close()
    observations = [
        json.loads(line) for line in (t.folder / "observations.jsonl").read_bytes().splitlines()
    ]
    assert [row["moved"] for row in observations] == [False, False, True]
    assert all("red1" in row["visible"] for row in observations)
    run = json.loads((t.folder / "result.json").read_bytes())
    assert run["actions"] == 31
    assert run["metrics"]["observed_before"] and run["metrics"]["observed_after"]
    assert run["metrics"]["displacement_m"] >= 0.05


@pytest.mark.mujoco
def test_real_inventory(tmp_path, assets):
    t = Trial(None, tmp_path, 3, 42, "C", "audit", "scripted", "none", version="v4.2")
    try:
        t.call("begin", {})
        t.call("move_forward", {"distance": 0.35})
        t.call("observe", {"camera": "mast"})
        t.call("move_backward", {"distance": 0.7})
        t.call("rotate", {"angle": math.pi})
        t.call("observe", {"camera": "mast"})
        t.call("finish", {"answer": dict(cubes=3, boites=1, bouteilles=1, tasses=1)})
    finally:
        t.close()
    run = json.loads((t.folder / "result.json").read_bytes())
    assert run["success"], run
    assert run["metrics"]["tables_visited"] == 2
