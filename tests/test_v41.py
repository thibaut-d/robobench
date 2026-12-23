"""Protocol boundaries, offline diagnostics and live MuJoCo, without providers."""

import json
from contextlib import closing
from datetime import date

import pytest

from robobench import benchmark
from robobench.mj.assets import verified
from robobench.native import Trial
from robobench.providers import Reply
from robobench.science import archive, scorecard
from robobench.v4 import catalog as v4
from robobench.v41 import catalog, grading
from robobench.v41.contacts import Touch


def test_changed_prompts_and_provenance():
    for seed in (42, 43):
        for n in range(1, 30):
            prior, old = v4.details(n, seed, "mujoco", "v4")
            task, info = catalog.details(n, seed, "mujoco", "v4.1")
            assert info["protocol"] == "v4.1"
            changed = n in v4.MODULES
            assert (task != prior) == changed
            assert (old["scene_sha256"] != info["scene_sha256"]) == changed
            assert (catalog.CONTACT in task.prompt) == changed
            assert task.max_actions == prior.max_actions and task.max_seconds == prior.max_seconds
    assert "pupitre" in catalog.CATALOG[28].prompt
    assert "REBUT" in catalog.CATALOG[28].prompt
    assert "s’éteint" in catalog.ORDER
    assert "deux galets" not in catalog.ORDER and "trois galets" not in catalog.ORDER
    assert "REBUT" not in v4.CATALOG[28].prompt
    assert archive.protocol_id("robobench-v4.1") != archive.protocol_id("robobench-v4")


def test_forces_and_impulse_thresholds():
    t = Touch(None)
    assert t.add(20, 0.002, 0) == 0
    assert t.add(20, 0.006, 0) == 1
    assert t.add(10, 0.09, 0) == 2
    assert Touch(None).add(30, 0.002, 0) == 1
    assert Touch(None).add(120, 0.002, 0) == 2
    assert Touch(None).add(1, 0.002, 0.005) == 1
    assert Touch(None).add(1, 0.002, 0.03) == 2


def test_contact_scores_require_evidence():
    m = dict(planted=4, stable=True, damaged_stems=0)
    assert grading.grade(20, True, "finished", 0, m)["points"] is None
    m.update(
        minor_contacts=3,
        heavy_contacts=0,
        peak_normal_n=5.0,
        max_impulse_ns=0.05,
        max_shift_m=0.001,
    )
    assert grading.grade(20, True, "finished", 0, m)["points"] == 100
    m.update(contact_episodes=1, extended_episodes=0, peak_normal_n=50.0)
    mild = grading.grade(20, False, "finished", 1, m)
    m.update(heavy_contacts=1, peak_normal_n=130.0)
    assert grading.grade(20, False, "finished", 1, m)["points"] < mild["points"]
    with pytest.raises(ValueError):
        grading.grade(20, False, "finished", 1, m | dict(max_shift_m=-1))
    assert (
        grading.grade(24, False, "abandoned", 1, dict(human_hit=True, sorted_objects=8))["points"]
        == 0
    )


@pytest.fixture
def assets():
    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))


@pytest.mark.mujoco
def test_reject_bin_is_a_separate_physical_destination(assets):
    from robobench.v41 import rollers
    from robobench.v41.runtime import Rig

    with closing(Rig(28)) as rig:
        deck = rig.m.geom("station_deck")
        floor = rig.m.geom("reject_floor")
        assert floor.pos[1] - floor.size[1] > deck.pos[1] + deck.size[1]
        assert tuple(floor.pos[:2]) == rollers.REJECT
        assert rollers.REJECT not in rollers.RACK_SEATS
        assert rig.m.body("reject_label").geomnum[0] > 2
        for wall in ("end_near", "end_far", "side_near", "side_far"):
            assert rig.m.geom("reject_" + wall).contype[0] != 0


@pytest.mark.mujoco
def test_six_rack_positions_have_matching_markers_and_physical_supports(assets):
    import numpy as np

    from robobench.v41 import rollers
    from robobench.v41.runtime import Rig

    with closing(Rig(28)) as rig:
        assert len(rollers.RACK_SEATS) == 6
        m = rig.m
        for series, y in zip(("A", "B"), rollers.ROWS, strict=True):
            for x in rollers.OUT:
                assert (x, y) in rollers.RACK_SEATS
                marker = np.isclose(m.geom_pos, (x, y, 0.7402)).all(axis=1)
                assert marker.sum() == 1
                np.testing.assert_allclose(m.geom_rgba[marker][0, :3], rollers.COLOR[series])
                for sign in (-1, 1):
                    center = (x + sign * 0.023, y, rollers.TABLE + rollers.LIFT * 0.42)
                    foot = np.isclose(m.geom_pos, center).all(axis=1)
                    assert np.any(foot & (m.geom_contype != 0))


@pytest.mark.mujoco
def test_cylinder_and_empty_gripper(assets):
    import mujoco as mj

    from robobench.v41 import rollers
    from robobench.v41.runtime import Rig

    with closing(Rig(28)) as rig:
        for name in ("coreA0", "coreB0", "leftA0", "rightB1"):
            assert any(
                rig.m.geom_type[i] == mj.mjtGeom.mjGEOM_CYLINDER and rig.m.geom_contype[i]
                for i in range(rig.m.ngeom)
                if rig.m.geom_bodyid[i] == rig.m.body(name).id
            )
        rig.robot.close_gripper()
        assert rig.collisions == 0 and not rig.contacts
        assert rig.sensor_log.minor == 0
        assert len(rollers.LIGHTS) == 9
        assert not any(rollers._seats(rig))
        assert not rig.verdict()["success"]


@pytest.mark.mujoco
def test_generic_instructions_reach_camera_client(tmp_path, assets):
    class Recorder:
        settings = {"local": True, "model": "scripted", "provider": "test"}

        def complete(self, messages, tools, *, timeout):
            assert messages[1]["content"] == catalog.CATALOG[28].prompt
            assert messages[1]["image"]
            assert not {"contacts", "objects", "scene_sha256"} & messages[1].keys()
            return Reply("", [dict(name="finish", arguments=dict(answer={}))])

    d = benchmark.experiment(None, tmp_path, Recorder(), 28, 42, "C", 1, version="v4.1")
    run = json.loads((d / "result.json").read_bytes())
    assert run["grading"]["rubric"] == "v4.1"
    assert not run["success"]
    assert grading.MEASUREMENTS <= run["metrics"].keys()


@pytest.mark.mujoco
def test_native_instructions_and_archive(tmp_path, assets):
    t = Trial(
        None,
        tmp_path,
        25,
        42,
        "C",
        "integration-test",
        "scripted",
        "none",
        version="v4.1",
        record_poses=True,
    )
    try:
        begin = t.call("begin", {})
        assert begin["mission"] == catalog.CATALOG[25].prompt
        assert not {"objects", "contacts", "initial", "events", "scene_sha256"} & begin.keys()
        t.call("finish", {"answer": {"missing": {"crème": 1}}})
    finally:
        t.close()
    entry = json.loads((t.folder / "result.json").read_bytes())
    assert entry["metrics"]["stock_report_correct"]
    series = archive.collect([tmp_path], [42], 1, date(2026, 12, 21), "unknown", "robobench-v4.1")
    assert archive.scores(series)["score"] is None
    assert "Parapharmacie" in scorecard.render([series])["README.md"]
    with pytest.raises(ValueError, match="Versions"):
        archive.trial(t.folder, "robobench-v4")


@pytest.mark.mujoco
def test_workbench_strike_trips_protection(assets):
    from robobench.v41.runtime import Rig

    with closing(Rig(28)) as rig:
        hits = []
        rig.hit_log = hits.append
        rig.move(0.575, 0.33, 0.970)
        with pytest.raises(RuntimeError, match="Contact inattendu"):
            rig.move(0.575, 0.33, 0.737)
        assert rig.collisions > 0
        assert rig.sensor_log.severe > 0 and rig.sensor_log.impulse > 0
        assert any("station_deck" in h["geoms"] and h["severity"] == "heavy" for h in hits)


@pytest.mark.mujoco
def test_gentle_table_touch_then_withdrawal(assets):
    from robobench.v41.rollers import TABLE
    from robobench.v41.runtime import Rig

    with closing(Rig(28)) as rig:
        rig.move(0.575, 0.33, 0.970)
        rig.move(0.575, 0.33, 0.770)
        pad = rig.d.geom("right_pad1")
        bottom = pad.xpos[2] - abs(pad.xmat[-3:]) @ rig.m.geom("right_pad1").size
        # Approach in small increments relative to the measured pad clearance.
        for gap in (0.0004, 0.0002, 0.0001, 0.00004, 0.0, -0.00003, -0.00005):
            rig.move(0.575, 0.33, float(0.770 + TABLE - bottom + gap))
            if rig.sensor_log.minor:
                break
        rig.move(0.575, 0.33, 0.795)
        rig.wait(0.2)
        assert rig.sensor_log.minor and rig.collisions == 0
        assert 0 < rig.sensor_log.peak < 30
        assert 0 < rig.sensor_log.impulse < 0.15
