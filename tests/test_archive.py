"""Archive math on synthetic trials and an offline rebuild of the published records."""

import json
from dataclasses import asdict
from datetime import date
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from robobench.science.archive import TASKS, Archive, collect, digest, protocol_id, scores
from robobench.science.missions import MISSIONS
from robobench.science.scorecard import render, write


def sample(effort="low", repeat=1):
    return Archive.model_validate(
        dict(
            version="robobench-v1",
            revision="unknown",
            protocol_sha256=protocol_id(),
            seeds=[42],
            repeat=repeat,
            campaign_date=date(2026, 1, 1),
            setup=dict(
                model="demo",
                agent="native/codex",
                provider="test",
                requested_effort=effort,
                level="C",
                gripper="grip",
                engine="mujoco",
                engine_version="4.2.0",
                assets_revision="abc",
                tools_sha256=digest([]),
                prompt_sha256=digest("hello"),
                max_requests=None,
                max_tokens=None,
                stream=None,
                protocol=None,
            ),
            entries=[
                dict(
                    mission=n,
                    source_sha256=digest((effort, n, i)),
                    seed=42,
                    success=True,
                    status="finished",
                    actions=MISSIONS[n].max_actions // 2,
                    seconds=MISSIONS[n].max_seconds / 4,
                    sim_seconds=0,
                    wall_seconds=None,
                    collisions=0,
                    requests=None,
                    input_tokens=None,
                    output_tokens=None,
                    cost_usd=None,
                    metrics={},
                )
                for n in TASKS
                for i in range(repeat)
            ],
        )
    )


def test_balanced_repetitions_and_failed_trials():
    a = sample(repeat=2)
    a.entries[0].success = False
    a.entries[0].actions = 0
    a.entries[1].collisions = 1
    r = scores(a)
    assert r["score"] == 95
    assert r["axes"]["Perception"] == 75
    assert r["axes"]["Navigation"] == 100
    assert r["axes"]["Sans collision"] == 90
    assert r["axes"]["Marge en actions"] == 47.5
    assert r["axes"]["Marge en temps"] == 71.25


def test_unknown_is_not_a_zero():
    a = sample()
    a.entries[0].seconds = None
    assert scores(a)["axes"]["Marge en temps"] is None
    assert scores(a)["score"] == 100
    assert "radar.svg" not in render([a])
    a.entries[0].success = None
    assert scores(a)["score"] is None
    assert scores(a)["unscored"] == 1
    a.entries.pop(0)
    assert scores(a)["score"] is None
    assert "radar.svg" not in render([a])
    with pytest.raises(ValueError):
        render([a, sample("high")])


def test_comparison_and_compatibility(tmp_path):
    a, b = sample(), sample("high")
    files = render([a, b])
    ET.fromstring(files["radar.svg"])
    write(tmp_path, files)
    write(tmp_path, files, check=True)
    with pytest.raises(ValueError):
        write(tmp_path, files)
    (tmp_path / "score.json").write_text("{}")
    with pytest.raises(ValueError):
        write(tmp_path, files, check=True)
    for field, value in [
        ("level", "B"),
        ("agent", "generic"),
        ("max_requests", 10),
        ("requested_effort", "unknown"),
        ("tools_sha256", digest({})),
    ]:
        c = b.model_copy(deep=True)
        setattr(c.setup, field, value)
        with pytest.raises(ValueError):
            render([a, c])
    with pytest.raises(ValueError):
        render([a, sample("high", 2)])


def test_reject_duplicate_and_unplanned():
    a = sample()
    a.entries[0].source_sha256 = a.entries[1].source_sha256
    with pytest.raises(ValueError, match="dupliqué"):
        Archive.model_validate_json(a.model_dump_json())
    a = sample()
    a.entries[0].mission = 2
    with pytest.raises(ValueError, match="plan"):
        Archive.model_validate_json(a.model_dump_json())


def test_private_input_is_filtered(tmp_path):
    a = sample()
    d = tmp_path / "trial"
    d.mkdir()
    r = a.entries[0].model_dump() | a.setup.model_dump()
    r.update(answer="DO_NOT_PUBLISH", reason="DO_NOT_PUBLISH", metrics={"notes": "DO_NOT_PUBLISH"})
    c = dict(
        simulator=dict(
            level="C",
            engine="mujoco",
            engine_version="4.2.0",
            assets_revision="abc",
            gripper="grip",
            seed=42,
            scene="room",
            max_seconds=120,
            experiment=True,
        ),
        task=asdict(MISSIONS[1]),
        tools=[],
        settings=dict(key="DO_NOT_PUBLISH"),
        system="DO_NOT_PUBLISH",
    )
    (d / "config.json").write_text(json.dumps(c))
    (d / "result.json").write_text(json.dumps(r))

    def extract():
        return collect([tmp_path], [42], 1, date(2026, 1, 1), "unknown")

    assert "DO_NOT_PUBLISH" not in extract().model_dump_json()
    r["model"] = "sk-fake"
    (d / "result.json").write_text(json.dumps(r))
    with pytest.raises(ValueError):
        extract()
    (d / "result.json").unlink()
    with pytest.raises(ValueError, match="incomplet"):
        extract()


def test_public_archives_reproducible():
    paths = list((Path(__file__).parents[1] / "experiments").glob("*/trials.json"))
    assert paths
    for p in paths:
        a = Archive.model_validate_json(p.read_bytes())
        write(p.parent, render([a]), check=True)


@pytest.mark.parametrize("level", ["A", "B", "C"])
def test_astra_effort_comparison(level):
    root = Path(__file__).parents[1] / "experiments"
    campaign = "2026-12-19-astra"
    series = []
    for effort in ("low", "medium", "high"):
        folder = root / f"{campaign}-{level.lower()}42-{effort}"
        trial_data = Archive.model_validate_json((folder / "trials.json").read_bytes())
        assert trial_data.setup.requested_effort == effort
        assert trial_data.setup.level == level
        assert trial_data.setup.model == "gpt-6.3-astra"
        assert trial_data.seeds == [42] and trial_data.repeat == 1
        series.append(trial_data)
    write(root / campaign / level, render(series), check=True)
