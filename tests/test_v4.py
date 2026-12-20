"""Protocol isolation and direct MuJoCo checks. Never start a model."""

import json
from contextlib import closing
from datetime import date

import pytest

from robobench import protocol32
from robobench.mj.assets import verified
from robobench.native import Trial
from robobench.science import archive, scorecard
from robobench.v4 import catalog, grading


def test_v4_separates_only_five_tasks():
    assert set(catalog.CATALOG) == set(range(1, 30))
    assert set(catalog.MODULES) == {20, 21, 25, 26, 28}
    for seed in (42, 43):
        for n in catalog.CATALOG:
            new, info = catalog.details(n, seed, "mujoco", "v4")
            old, previous = protocol32.details(n, seed, "mujoco", "v3.2")
            assert info["protocol"] == "v4"
            assert (new != old) == (n in catalog.MODULES)
            assert (info["scene_sha256"] != previous["scene_sha256"]) == (n in catalog.MODULES)
    assert archive.protocol_id("robobench-v4") != archive.protocol_id("robobench-v3.2")


def test_v4_partial_and_missing_evidence():
    m = dict(planted=2, stable=True, damaged_stems=0)
    assert grading.grade(20, False, "finished", 0, m)["points"] == 50
    assert grading.grade(20, False, "finished", 1, m)["points"] is None
    with pytest.raises(ValueError):
        grading.grade(20, True, "finished", 0, m)
    assert grading.grade(20, None, "provider_error", None, {})["points"] is None
    m.update(contact_episodes=1, extended_episodes=0)
    assert grading.grade(20, False, "finished", 1, m)["points"] < 50


def test_v4_roller_cycles_are_a_private_list():
    m = dict(accepted=5, isolated=True, violation=False, stable_seconds=2.1, cycles=[])
    assert grading.grade(28, True, "finished", 0, m)["points"] == 100
    assert "cycles" not in grading.allowed(28)
    m.update(stable_seconds=1.5)
    with pytest.raises(ValueError):
        grading.grade(28, True, "finished", 0, m)


def assets():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))


@pytest.mark.mujoco
@pytest.mark.parametrize("mission", catalog.MODULES)
def test_v4_idle_never_succeeds(mission):
    from robobench.v4.runtime import Rig

    assets()
    with closing(Rig(mission)) as cell:
        cell.wait(0.15)
        result = cell.verdict()
        assert not result["success"]
        assert not cell.collisions
        assert grading.grade(mission, False, "finished", 0, result)["points"] == 0


@pytest.mark.mujoco
def test_v4_native_answer_and_archive(tmp_path):
    assets()
    t = Trial(
        None,
        tmp_path,
        25,
        42,
        "C",
        "integration-test",
        "scripted",
        "none",
        version="v4",
        record_poses=True,
    )
    try:
        result = t.call("begin", {})
        assert result["image"] and result["mission"] == catalog.PROMPTS[25]
        assert not {"contacts", "objects", "initial", "events", "scene_sha256"} & result.keys()
        t.call("finish", {"answer": {"missing": {"crème": 1}}})
    finally:
        t.close()
    entry = json.loads((t.folder / "result.json").read_bytes())
    assert (t.folder / "poses.bin").stat().st_size > 0
    assert json.loads((t.folder / "lights.jsonl").read_bytes())["rgba"] == {}
    assert entry["success"] is False
    assert entry["metrics"]["stock_report_correct"]
    assert entry["grading"]["rubric"] == "v4"
    a = archive.collect([tmp_path], [42], 1, date(2026, 12, 20), "unknown", "robobench-v4")
    assert archive.scores(a)["score"] is None
    assert "Parapharmacie" in scorecard.render([a])["README.md"]
    with pytest.raises(ValueError, match="Versions"):
        archive.trial(t.folder, "robobench-v3.2")
