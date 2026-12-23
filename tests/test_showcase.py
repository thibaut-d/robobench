"""Offline checks for the public projection, independent of worktree media."""

from pathlib import Path

import pytest

from robobench.science.archive import Archive
from robobench.showcase import __main__ as builder
from robobench.showcase.catalog import missions
from robobench.showcase.data import series
from robobench.showcase.media import movie, verify_course, verify_reference
from robobench.v43.catalog import details


def archive(name):
    return Archive.model_validate_json((Path("experiments") / name / "trials.json").read_bytes())


def test_preview_does_not_export_worktree_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    builder.build(tmp_path / "absent")
    root = tmp_path / builder.OUT
    assert (root / "index.html").exists()
    assert not list(root.rglob("*.mp4"))
    assert not list(root.rglob("*.json"))
    assert "../" not in (root / "data.js").read_text("utf8")


def test_scene_and_movie_versions_are_separate():
    rows = missions({"ref32-24": {}, "visitor": {}, "refv4-20": {}, "ref32-20": {}})
    assert len(rows) == 29
    assert rows[23]["refs"] == ["visitor", "ref32-24"]
    assert rows[19]["refs"] == ["refv4-20", "ref32-20"]
    assert not rows[0]["refs"]


def test_current_films_precede_both_excerpt_and_archives():
    clips = {f"ref43-{n}": {} for n in range(1, 30)}
    clips.update({"ref32-24": {}, "visitor": {}, "refv4-20": {}})
    rows = missions(clips)
    assert all(row["refs"][0] == f"ref43-{row['n']}" for row in rows)
    assert rows[23]["refs"] == ["ref43-24", "visitor", "ref32-24"]
    assert rows[19]["refs"] == ["ref43-20", "refv4-20"]


def test_course_catalog_has_one_current_film_per_pilot():
    from robobench.flexsort import MISSION
    from robobench.softcourse import MISSIONS

    clips = {f"ref5-{n}": {} for n in range(30, 35)}
    rows = missions(clips)
    assert [row["n"] for row in rows] == list(range(1, 35))
    for n, task in {**MISSIONS, 34: MISSION}.items():
        row = rows[n - 1]
        assert row["pilot"] and row["refs"] == [f"ref5-{n}"]
        assert (row["prompt"], row["seconds"], row["actions"]) == (
            task.prompt,
            task.max_seconds,
            task.max_actions,
        )
    del clips["ref5-33"]
    with pytest.raises(ValueError, match="incomplète"):
        missions(clips)


@pytest.mark.parametrize("n", [31, 32, 33, 34])
def test_course_rejects_stale_scene_and_wrong_film(n):
    from robobench import flexsort, softcourse
    from robobench.flexsort.record import fingerprint as belt
    from robobench.softcourse.record import fingerprint as grip

    task = flexsort.MISSION if n == 34 else softcourse.MISSIONS[n]
    common = dict(
        success=True,
        controller="reference",
        engine="mujoco",
        frequency=100,
        scene_sha256=belt(42) if n == 34 else grip(n, 42),
        poses_sha256="poses",
    )
    if n == 34:
        common.update(mission=n, protocol=flexsort.VERSION, prompt=task.prompt)
        meta = dict(common, seed=42)
    else:
        common.update(trace_sha256="trace")
        meta = dict(common, mission=n, version=softcourse.VERSION, seed=42, prompt=task.prompt)
    film = dict(common, views=["exterior", "mast", "wrist"], speed=3, frames=100, sha256="film")
    verify_course(n, meta, film, "poses")
    for bad in [
        {"speed": 1},
        {"views": ["mast"]},
        {"scene_sha256": "old"},
        {"poses_sha256": "wrong"},
        {"success": False},
    ]:
        with pytest.raises(ValueError, match="incompatible"):
            verify_course(n, meta, film | bad, "poses")
    with pytest.raises(ValueError, match="incompatible"):
        verify_course(n, meta | {"prompt": "ancien"}, film, "poses")


def test_current_film_requires_complete_three_view_receipt():
    data = dict(
        mission=24,
        seed=42,
        **details(24, 42, "mujoco", "v4.3")[1],
        sim_ticks=301,
        frames=102,
        views=["exterior", "mast", "wrist"],
        speed=3,
    )
    verify_reference(24, data)
    for bad in (
        dict(mission=23),
        dict(protocol="v3.2"),
        dict(speed=2),
        dict(frames=101),
        dict(views=["mast"]),
        dict(scene_sha256="wrong"),
        dict(revision_sha256="wrong"),
    ):
        with pytest.raises(ValueError, match="incompatible"):
            verify_reference(24, data | bad)


def test_no_partial_ranking_or_private_truth():
    name = "2026-12-19-pilote-v3-astra"
    row = series(archive(name + "/notation"), name, {"astra3-20": {}})
    assert row["score"] is None and not row["axes"]
    assert row["scored"] == 4 and row["expected"] == 29
    assert row["trials"][0]["video"] == "astra3-20"
    assert all("metrics" not in t and "answer" not in t for t in row["trials"])
    assert row["trials"][1]["video"] is None


def test_full_and_legacy_series():
    name = "2026-12-19-astra-a42-low"
    row = series(archive(name), name, {})
    assert row["score"] == 80 and row["axes"] and row["effort"] == "low"
    name = "2026-12-19-astra-chambre-c42"
    old = series(archive(name), name, {})
    assert old["historical"] and old["trials"][0]["title"] == "Ranger la chambre"


def test_mismatched_film_is_rejected_before_copy(tmp_path):
    file = tmp_path / "test.mp4"
    file.write_bytes(b"test")
    with pytest.raises(ValueError, match="non conforme"):
        movie(tmp_path, file, "test", 20, "v4", "", "wrong")
