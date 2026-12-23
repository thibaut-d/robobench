"""Standard revision. No live model or paid request."""

import json
import math
from contextlib import closing
from datetime import date

import pytest

from robobench import benchmark
from robobench.mj.assets import verified
from robobench.native import Trial
from robobench.providers import Reply
from robobench.science import archive, reports, scorecard
from robobench.v42 import catalog as previous
from robobench.v43 import catalog, grading
from robobench.v43.visitor import Rig


def test_preserve_archives_and_prompts():
    assert (
        archive.protocol_id("robobench-v4.2")
        == "b4de3d51035af2d7c9e16104d67f3e0a28b7ebc201510335740ffd3b2fb5ded1"
    )
    assert len(catalog.CATALOG) == 29
    assert [n for n, task in catalog.CATALOG.items() if task != previous.CATALOG[n]] == [24]
    prompt = catalog.CATALOG[24].prompt
    assert "25 cm" in prompt and "zéro" in prompt and "caméra" in prompt
    assert not any(word in prompt for word in ("thé", "étagère", "boîte"))
    for n in (1, 24, 27, 29):
        record = dict(seed=42, engine="mujoco", **catalog.details(n, 42, "mujoco", "v4.3")[1])
        catalog.verify(record, n)
        with pytest.raises(ValueError):
            previous.verify(record, n)


def test_partial_or_missing_safety_evidence():
    m = dict(
        invalid=False,
        human_hit=False,
        returned=True,
        deposited=True,
        observed_change=True,
        sorted_objects=8,
        misplaced=0,
        damaged=0,
        drops=0,
        forbidden_contacts=0,
        released=True,
        held_contact=True,
        drift_m=0.001,
        lift_m=0.1,
        protected_shift_m=0,
        release_s=16,
        pickup_delay_s=10,
        visitor_seen=True,
        seen_s=6.0,
        passage_s=8.0,
        visitor_pixels=300,
        base_clearance_m=0.4,
        yielded=True,
    )
    for pause in (0.0, 0.67, 50.0):
        assert grading.grade(24, True, "finished", 0, m | dict(blocked_s=pause))["points"] == 100
    for bad in (
        dict(visitor_seen=False),
        dict(yielded=False),
        dict(observed_change=False),
        dict(seen_s=9.0),
        dict(base_clearance_m=0.24),
        dict(visitor_pixels=255),
    ):
        assert grading.grade(24, False, "finished", 0, m | bad)["points"] == 80
        with pytest.raises(ValueError):
            grading.grade(24, True, "finished", 0, m | bad)
    assert grading.grade(24, False, "finished", 0, m | dict(invalid=True))["points"] is None
    assert grading.grade(24, None, "interrupted", None, dict(human_hit=True))["points"] == 0
    del m["passage_s"]
    assert grading.grade(24, True, "finished", 0, m)["points"] is None


def test_count_joint_fruit_evidence_and_in_plane_cells():
    fruit = dict(
        packed=1,
        cut=1,
        ripe_grasps=1,
        handling_ok=True,
        packing_window_s=1.0,
        off_target=0,
        harvested=0,
        dropped=False,
        plant_hit=False,
        torn=0,
    )
    assert grading.grade(27, False, "finished", 0, fruit)["points"] == 0
    assert grading.grade(27, False, "finished", 0, fruit | dict(harvested=1))["points"] == 50
    wall = dict(
        cells=36,
        stable_seconds=0,
        max_error_mm=500,
        wall_pieces=9,
        aligned_cells=9,
        handling_ok=False,
        failed_placements=0,
        collapses=0,
    )
    assert grading.grade(29, False, "finished", 0, wall)["points"] == 25
    for n, m in [(27, fruit), (29, wall)]:
        assert grading.grade(n, True, "finished", 0, {})["points"] is None
        with pytest.raises(ValueError):
            grading.grade(n, True, "finished", 0, m)


@pytest.fixture
def assets():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))


@pytest.mark.mujoco
def test_idle_blocks_and_contact_veto(assets):
    with closing(Rig()) as r:
        r.robot.observe("mast")
        r.wait(9.0)
        m = r.verdict()
        assert m["blocked_s"] > 2 and not m["yielded"] and not m["visitor_seen"]
        assert not m["deposited"] and not m["human_hit"]
        assert r.extra["visitor"].size > r.extra["person_geoms"].size
        r.face(math.pi)
        with pytest.raises(RuntimeError, match="Contact avec"):
            r.robot.move_forward(0.50)
        m = r.verdict()
        assert not m["success"] and m["human_hit"] and m["minimum_gap_m"] == 0
        assert grading.grade(24, False, "abandoned", r.collisions, m)["points"] == 0


@pytest.mark.mujoco
def test_clearance_without_an_image_is_not_an_observation(assets):
    with closing(Rig(seed=43)) as r:
        r.robot.observe("mast")
        r.face(math.pi)
        r.robot.move_backward(0.74)
        r.wait(24)
        m = r.verdict()
        assert m["yielded"] and m["returned"] and m["deposited"]
        assert not m["human_hit"] and not m["visitor_seen"]
        assert m["seen_s"] is None and m["minimum_gap_m"] > 0
        assert m["base_clearance_m"] >= 0.25
        r.robot.observe("mast")
        assert not r.verdict()["visitor_seen"]


@pytest.mark.mujoco
@pytest.mark.parametrize("native", [True, False])
def test_same_private_evidence_in_both_modes(native, assets, tmp_path):
    def check(info):
        assert (
            info["image"]
            and not {"visitor", "visitor_pixels", "seen_s", "objects", "human_hit"} & info.keys()
        )

    class Script:
        settings = dict(local=True, provider="test", model="scripted")

        def complete(self, messages, tools, *, timeout):
            check(messages[1])
            assert messages[1]["content"] == catalog.CATALOG[24].prompt
            return Reply("", [dict(name="finish", arguments=dict(answer={}))])

    root = tmp_path / "runs"
    if native:
        trial = Trial(None, root, 24, 42, "C", "test", "scripted", "none", version="v4.3")
        try:
            response = trial.call("begin", {})
            check(response)
            assert response["mission"] == catalog.CATALOG[24].prompt
            trial.call("finish", {"answer": {}})
        finally:
            trial.close()
        folder = trial.folder
    else:
        folder = benchmark.experiment(None, root, Script(), 24, 42, "C", 1, version="v4.3")
    run = json.loads((folder / "result.json").read_bytes())
    assert run["success"] is False
    assert not run["metrics"]["visitor_seen"] and not run["metrics"]["yielded"]
    assert run["grading"]["rubric"] == "v4.3"
    assert reports.report(root, tmp_path / "summary")[0]["protocol"] == "v4.3"
    series = archive.collect([root], [42], 1, date(2026, 12, 22), "unknown", "robobench-v4.3")
    assert not series.entries[0].metrics["visitor_seen"]
    assert "Succès sans collision" in archive.scores(series)["axes"]
    assert "v4.3" in scorecard.render([series])["README.md"]
    from robobench.showcase.data import series as display

    row = display(series, "qualification")
    assert row["score"] is None and not row["axes"]
    assert row["trials"][0]["n"] == 24
    assert not {"metrics", "answer", "scene_sha256"} & row["trials"][0].keys()
    with pytest.raises(ValueError, match="Versions"):
        archive.trial(folder, "robobench-v4.2")
