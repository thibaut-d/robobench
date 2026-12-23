"""Offline checks for the public projection, independent of worktree media."""

import json
from pathlib import Path

import pytest

from robobench.showcase import __main__ as builder
from robobench.showcase.catalog import missions
from robobench.showcase.data import read_series
from robobench.showcase.media import movie, verify_course, verify_reference
from robobench.v43.catalog import details


def test_preview_does_not_export_worktree_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    builder.build()
    root = tmp_path / builder.OUT
    assert (root / "index.html").exists()
    assert not list(root.rglob("*.mp4"))
    assert not list(root.rglob("*.json"))
    assert "../" not in (root / "data.js").read_text("utf8")


def test_current_catalog_by_default(monkeypatch, capsys):
    import sys

    from robobench import cli

    monkeypatch.setattr(sys, "argv", ["robobench", "missions"])
    cli.main()
    rows = capsys.readouterr().out.splitlines()
    assert len(rows) == 34
    assert "bloc fragile" in rows[30]
    assert "modules électroniques" in rows[32]
    assert "tapis" in rows[33]


@pytest.mark.parametrize("old", ["v2", "v3", "v3.2", "v4", "v4.1", "v4.2"])
def test_obsolete_versions_cannot_start_campaign(monkeypatch, old):
    import sys

    from robobench import cli

    for command in ("missions", "reference", "bench"):
        monkeypatch.setattr(sys, "argv", ["robobench", command, "--version", old])
        with pytest.raises(SystemExit) as exc:
            cli.main()
        assert exc.value.code == 2


def test_replaced_references_are_never_selected():
    clips = {"ref32-24": {}, "visitor": {}, "refv4-20": {}, "ref32-20": {}}
    assert all(row["ref"] is None for row in missions(clips))
    clips.update({f"ref43-{n}": {} for n in range(1, 30)})
    assert all(row["ref"] == f"ref43-{row['n']}" for row in missions(clips))


def test_course_catalog_has_one_current_film_per_pilot():
    from robobench.flexsort import MISSION
    from robobench.softcourse import MISSIONS

    clips = {f"ref5-{n}": {} for n in range(30, 35)}
    rows = missions(clips)
    assert [row["n"] for row in rows] == list(range(1, 35))
    for n, task in {**MISSIONS, 34: MISSION}.items():
        row = rows[n - 1]
        assert row["pilot"] and row["ref"] == f"ref5-{n}"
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


def test_replaced_results_never_resurface(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for version in ("v1", "v2", "v3", "v3.2", "v4", "v4.1", "v4.2"):
        folder = Path("experiments") / version
        folder.mkdir(parents=True)
        (folder / "trials.json").write_text(json.dumps({"version": "robobench-" + version}))
    assert read_series() == []


def test_reject_stale_pages_export(tmp_path):
    from robobench.showcase.pages import export

    for clips, rows in [({"visitor": {}}, []), ({}, [{"version": "v4"}]), ({"astra3-20": {}}, [])]:
        data = dict(missions=[], series=rows, clips=clips)
        (tmp_path / "data.js").write_text("const DATA = " + json.dumps(data) + ";")
        with pytest.raises(ValueError, match="obsolète"):
            export(tmp_path, tmp_path / "public", "medias-2026-12")


def test_mismatched_film_is_rejected_before_copy(tmp_path):
    file = tmp_path / "test.mp4"
    file.write_bytes(b"test")
    with pytest.raises(ValueError, match="non conforme"):
        movie(tmp_path, file, "test", 20, "v4", "", "wrong")
