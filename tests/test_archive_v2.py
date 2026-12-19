"""Synthetic records only. No robot, client, credentials or provider are needed."""

import json
import sys
from dataclasses import asdict
from datetime import date
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from robobench.cli import main
from robobench.science.archive import (
    AXES_V2,
    TASKS_V2,
    Archive,
    collect,
    digest,
    protocol_id,
    scores,
)
from robobench.science.challenges import fingerprint
from robobench.science.missions import MISSIONS
from robobench.science.scorecard import render

VERSION = "robobench-v2"
DAY = date(2026, 1, 1)


def test_original_bedroom_archive_is_readable_but_not_comparable(tmp_path):
    path = Path(__file__).parents[1] / "experiments/2026-12-19-astra-chambre-c42/trials.json"
    previous = Archive.model_validate_json(path.read_bytes())
    fixture_trial(tmp_path, 20)
    current = collect([tmp_path], [42], 1, DAY, "unknown", version=VERSION)
    assert previous.protocol_sha256 != current.protocol_sha256
    with pytest.raises(ValueError, match="protocoles différents"):
        render([previous, current])


def fixture_trial(root, n, seed=42):
    folder = root / f"case-{n}-{seed}"
    folder.mkdir(parents=True)
    task = asdict(MISSIONS[n])
    hardware = dict(
        engine="mujoco",
        engine_version="4.2.0",
        assets_revision="abc",
        gripper="2F-85",
        seed=seed,
        level="C",
    )
    if n > 10:
        hardware["scene_sha256"] = fingerprint(n, seed)
    config = dict(
        simulator=dict(
            **hardware,
            experiment=True,
            scene=task["scene"],
            max_seconds=task["max_seconds"],
            disturb_at=30 if n == 10 else None,
        ),
        settings={},
        tools=[],
        task=task,
    )
    result = dict(
        **hardware,
        model="fixture",
        agent="generic",
        provider="synthetic",
        mission=n,
        status="finished",
        success=True,
        actions=2,
        seconds=4.0,
        collisions=0,
        metrics={"damaged": 0, "private_trace": "secret"} if n > 10 else {},
    )
    (folder / "config.json").write_text(json.dumps(config))
    (folder / "result.json").write_text(json.dumps(result))
    return folder


@pytest.fixture
def bundle(tmp_path):
    for n in TASKS_V2:
        fixture_trial(tmp_path, n)
    return collect([tmp_path], [42], 1, DAY, "unknown", version=VERSION)


def test_v2_balance_damage_and_skill_axes(bundle):
    # A clean failure, a damaged failure, and a success with a collision.
    bundle.entries[10].success = False
    bundle.entries[19].success = False
    bundle.entries[19].metrics["damaged"] = 1
    bundle.entries[0].collisions = 2
    result = scores(bundle)
    assert result["expected"] == result["scored"] == 20
    assert result["score"] == 90
    axes = result["axes"]
    assert tuple(axes) == AXES_V2
    assert axes["Accès contraint"] == 80
    assert axes["Prises délicates"] == 100
    assert axes["Tri par étiquette"] == pytest.approx(200 / 3)
    assert axes["Sans collision"] == 85
    assert axes["Sans dommage"] == 90
    assert "secret" not in bundle.model_dump_json()
    files = render([bundle])
    assert "Résultats v2" in files["README.md"]
    assert "20 · Rangement de la chambre" in files["README.md"]
    chart = ET.fromstring(files["radar.svg"])
    assert len(chart.findall("{*}circle")) == len(AXES_V2) == 12
    assert set(axes) <= {e.text for e in chart.findall("{*}text")}
    assert json.loads(files["score.json"])["version"] == VERSION


def test_v2_missing_verdict_or_missing_measurement(bundle):
    item = bundle.entries[-1]
    item.success = False
    item.status = "budget"
    item.metrics.clear()
    assert scores(bundle)["score"] == 95
    assert scores(bundle)["axes"]["Sans dommage"] is None
    assert "radar.svg" not in render([bundle])
    item.success = None
    assert scores(bundle)["score"] is None
    assert scores(bundle)["unscored"] == 1
    bundle.entries.pop()
    assert scores(bundle)["score"] is None
    assert scores(bundle)["observed"] == 19


def test_v2_cannot_mix_protocols_or_omit_legacy_missions(bundle, tmp_path):
    v1 = bundle.model_dump()
    v1.update(version="robobench-v1", protocol_sha256=protocol_id())
    with pytest.raises(ValueError, match="hors protocole"):
        Archive.model_validate(v1)
    v1["entries"] = v1["entries"][:10]
    v1["setup"]["model"] = "other"
    with pytest.raises(ValueError, match="protocoles"):
        render([Archive.model_validate(v1), bundle])
    with pytest.raises(ValueError, match="robobench-v1"):
        collect([tmp_path], [42], 1, DAY, "unknown")
    bundle.entries = bundle.entries[10:]
    assert scores(bundle)["score"] is None


def test_v2_verifies_variants_and_scene_identity(bundle, tmp_path, monkeypatch):
    for n in TASKS_V2:
        fixture_trial(tmp_path, n, 43)
    full = collect([tmp_path], [42, 43], 1, DAY, "unknown", version=VERSION)
    assert scores(full)["expected"] == 40
    assert scores(full)["score"] == 100
    full.setup.model = "other"
    with pytest.raises(ValueError, match="conditions"):
        render([full, bundle])
    monkeypatch.setattr("robobench.science.challenges.fingerprint", lambda n, seed: digest("new"))
    with pytest.raises(ValueError, match="Version"):
        Archive.model_validate_json(bundle.model_dump_json())
    with pytest.raises(ValueError, match="Empreinte"):
        collect([tmp_path], [42], 1, DAY, "unknown", version=VERSION)


def test_v2_rejects_bad_seed_engine_or_inconsistent_metrics(bundle):
    for field in ("seed", "engine", "damage", "missing", "fractional"):
        raw = bundle.model_dump()
        if field == "seed":
            raw["seeds"] = [12, 42]
        elif field == "engine":
            raw["setup"]["engine"] = "isaac"
        elif field == "damage":
            raw["entries"][-1]["metrics"]["damaged"] = 1
        elif field == "missing":
            raw["entries"][-1]["metrics"].clear()
        else:
            raw["entries"][-1]["metrics"]["drops"] = 0.1
        with pytest.raises(ValueError):
            Archive.model_validate(raw)
    for metric, value in (
        ("forbidden_contacts", 1),
        ("drops", 1),
        ("misplaced", 1),
        ("released", False),
    ):
        raw = bundle.model_dump()
        raw["entries"][-1]["metrics"][metric] = value
        with pytest.raises(ValueError, match="Mesures physiques"):
            Archive.model_validate(raw)


def test_v2_cli_offline(tmp_path, monkeypatch):
    runs = tmp_path / "runs"
    out = tmp_path / "public"
    fixture_trial(runs, 20)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "robobench",
            "archive",
            "--runs",
            str(runs),
            "--out",
            str(out),
            "--seeds",
            "42",
            "--date",
            DAY.isoformat(),
            "--version",
            VERSION,
        ],
    )
    main()
    archive = out / "trials.json"
    assert Archive.model_validate_json(archive.read_bytes()).version == VERSION
    assert json.loads((out / "score.json").read_bytes())["series"][0]["score"] is None
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "robobench",
            "scores",
            "--input",
            str(archive),
            "--out",
            str(out),
            "--check",
        ],
    )
    main()
