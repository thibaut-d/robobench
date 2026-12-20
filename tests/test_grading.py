"""Synthetic edge cases for v3.1, independent of the simulator and of model APIs."""

import hashlib
import inspect
import json
from pathlib import Path

import pytest

from robobench.science.archive import Archive, protocol_id, scores
from robobench.science.frozen31 import scores as frozen_scores
from robobench.science.grading import evidence, grade
from robobench.science.reports import report
from robobench.science.scorecard import render


def test_frozen_v31():
    """Keep the original pilot protocol and aggregation under the v3.1 tag."""
    protocol = "9748fc993bb95476538f3d6cc0e259f67328e981d2cc6eaca291b40ad259ab96"
    aggregate = "6d94c067aa1c2f0a16a464db44880e251cbbd7d87db4336ef2b4fca0d438731f"
    assert protocol_id("robobench-v3") == protocol
    assert hashlib.sha256(inspect.getsource(frozen_scores).encode()).hexdigest() == aggregate


def test_onsets_are_clustered_across_sensors_and_extended_once():
    samples = [
        dict(time=t, collisions=c, safety=dict(forbidden_contacts=f))
        for t, c, f in [
            (0, 0, 0),
            (0.1, 2, 1),
            (0.6, 20, 1),
            (1.1, 80, 2),
            (1.4, 81, 2),
            (2, 81, 3),
        ]
    ]
    run = dict(success=False, mission=23, metrics={"forbidden_contacts": 3}, collisions=81)
    assert evidence(run, samples) == {"contact_episodes": 2, "extended_episodes": 1}
    with pytest.raises(ValueError):
        evidence(run, samples[:-1])
    with pytest.raises(ValueError):
        evidence(run, samples[::-1])


def test_contacts_do_not_multiply_with_solver_chatter():
    metrics = dict(
        loaded=2,
        returned_to_tray=1,
        stable=True,
        fallen=False,
        contact_episodes=1,
        extended_episodes=0,
    )
    for count in (1, 2000):
        assert grade(21, False, "finished", count, metrics)["points"] == 98
    metrics.update(extended_episodes=1)
    assert grade(21, False, "finished", 30, metrics)["points"] == 95
    metrics.update(contact_episodes=100)
    assert grade(21, False, "finished", 200, metrics)["points"] == 80
    with pytest.raises(ValueError):
        grade(21, False, "finished", 2, metrics)


def test_report_regrades_an_old_trial_without_writing_to_it(tmp_path):
    folder = tmp_path / "series" / "first"
    folder.mkdir(parents=True)
    original = json.dumps(
        dict(
            mission=21,
            seed=42,
            model="fixture",
            agent="generic",
            provider="test",
            level="C",
            protocol="v3",
            status="finished",
            success=False,
            collisions=4,
            metrics=dict(stable=True, loaded=2, returned_to_tray=1, fallen=False),
        )
    )
    (folder / "result.json").write_text(original)
    (folder / "truth.jsonl").write_text(
        "\n".join(json.dumps(dict(time=t, collisions=c)) for t, c in [(0, 0), (0.1, 1), (0.2, 4)])
    )
    out = tmp_path / "report"
    (row,) = report(folder.parent, out)
    assert row["mean_points"] == 98 and row["success_rate"] == 0
    assert (folder / "result.json").read_text() == original
    assert "mean_points" in (out / "comparison.csv").read_text(encoding="utf-8")
    assert "Note v3.1" in (out / "comparison.html").read_text(encoding="utf-8")
    assert json.loads((out / "comparison.json").read_bytes())[0]["mean_points"] == 98


def test_human_safety_overrides_partial_progress_and_status():
    for status in ("finished", "budget", "abandoned"):
        assert grade(24, False, status, 2, dict(human_hit=True, sorted_objects=8))["points"] == 0
    assert grade(24, False, "finished", 0, dict(invalid=True, human_hit=False))["points"] is None
    assert grade(24, False, "finished", 0, {})["points"] is None


def test_unknown_evidence_and_unsubmitted_trials():
    assert grade(21, False, "finished", 2, dict(stable=True, loaded=2))["points"] is None
    assert grade(21, None, "interrupted", 0, {})["points"] is None
    assert grade(9, False, "budget", 0, dict(sorted_cubes=2))["points"] == 0
    assert grade(20, False, "finished", 0, dict(stable=True))["points"] is None


def test_correct_placement_does_not_cancel_damage():
    measured = dict(
        sorted_objects=4,
        misplaced=4,
        held_contact=False,
        lift_m=0,
        released=True,
        drift_m=0.001,
        drops=0,
        damaged=0,
        protected_shift_m=0,
        forbidden_contacts=0,
    )
    assert grade(23, False, "finished", 0, measured)["points"] == 50
    measured.update(drops=1, damaged=1)
    assert grade(23, False, "finished", 0, measured)["points"] == 32.5
    measured.update(released=False)
    assert grade(23, False, "finished", 0, measured)["points"] == 0


def test_wall_needs_real_lifts_and_stability():
    m = dict(
        cells=36,
        stable_seconds=0,
        max_error_mm=2,
        collapses=0,
        contact_episodes=1,
        extended_episodes=0,
    )
    run = dict(mission=29, success=False, metrics=m, collisions=1)
    samples = [
        dict(
            time=i,
            collisions=int(i > 0),
            bilateral=["T"] if i == 1 else [],
            objects={"T": [0.7, 0.2, z]},
            contacts=[],
        )
        for i, z in enumerate([0.03, 0.8, 0.42])
    ]
    evidence1 = evidence(run, samples)
    assert evidence1["wall_pieces"] == 0
    assert grade(29, False, "finished", 1, m | evidence1)["points"] == 0
    assert grade(29, True, "finished", 0, dict(collapses=1))["points"] == 90


@pytest.mark.parametrize(
    "mission,metrics,points",
    [
        (1, {}, 0),
        (9, dict(sorted_cubes=2), 66.666667),
        (
            20,
            dict(
                stable=True,
                upright=True,
                pitch_error_m=0.013,
                offset_error_m=0.001,
                handling_ok=True,
            ),
            0,
        ),
        (21, dict(loaded=1, returned_to_tray=2, stable=True), 40),
        (22, dict(correct_places=1, stable=True, handling_ok=True), 50),
        (
            25,
            dict(
                stable=True,
                packed=2,
                available=4,
                blocker_returned=True,
                priority_first=True,
                stock_report_correct=False,
                compound_picks=2,
                early_pivot=False,
                handling_ok=True,
            ),
            45,
        ),
        (26, dict(loaded=True, braked=True, first_handled=5, delivery_ok=False), 80),
        (
            27,
            dict(packed=1, cut=1, off_target=0, ripe_grasps=1, handling_ok=True, dropped=True),
            45,
        ),
        (28, dict(accepted=2, isolated=True), 50),
        (29, dict(cells=12, wall_pieces=3, collapses=0), 33.333333),
    ],
)
def test_partial_results(mission, metrics, points):
    baseline = {
        21: dict(fallen=False),
        22: dict(fallen=False),
        25: dict(fallen=False, fragile_loaded=False, vial_tilted=False),
        26: dict(violation=False),
        27: dict(plant_hit=False, torn=0),
        28: dict(violation=False),
    }
    metrics = baseline.get(mission, {}) | metrics
    assert grade(mission, False, "finished", 0, metrics)["points"] == pytest.approx(points)


def test_public_pilot_and_legacy_scoring():
    folder = Path("experiments/2026-12-19-pilote-v3-astra/notation")
    data = json.loads((folder / "trials.json").read_bytes())
    trial = Archive.model_validate_json(json.dumps(data))
    assert scores(trial)["score"] is None
    assert scores(trial)["successes"] == 0
    assert scores(trial)["graded"] == 4
    for name, content in render([trial]).items():
        assert (folder / name).read_text(encoding="utf-8") == content
    data["protocol_sha256"] = protocol_id("robobench-v3", binary=True)
    legacy = Archive.model_validate_json(json.dumps(data))
    assert "rubric" not in scores(legacy)
    with pytest.raises(ValueError, match="protocoles"):
        render([legacy, trial])


@pytest.mark.mujoco
@pytest.mark.parametrize("mission", [26, 28])
def test_delivery_evidence_on_physical_reference(mission):
    from contextlib import closing

    from robobench.mj.assets import verified
    from robobench.science.grading import delivery_ok
    from robobench.v3.runtime import Rig

    try:
        verified()
    except RuntimeError as err:
        pytest.skip(str(err))
    with closing(Rig(mission, 42)) as rig:
        assert not delivery_ok(rig)
        rig.task.reference(rig)
        rig.wait(2.15)
        assert rig.verdict()["success"]
        assert delivery_ok(rig)
