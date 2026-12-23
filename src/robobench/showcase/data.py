"""Build the display data from official archives. Never export raw run files."""

import json
import re
from pathlib import Path
from typing import Any

from robobench.science.archive import Archive, protocol_id, scores
from robobench.science.scorecard import render

from .media import read

Row = dict[str, Any]


ACTIVE = "robobench-v4.3"


def series(a: Archive, slug: str) -> Row:
    if a.version != ACTIVE or protocol_id(a.version) != a.protocol_sha256:
        raise ValueError("Série hors du protocole actif")
    result = scores(a)
    version = a.version.removeprefix("robobench-")
    if not re.fullmatch(r"[a-zA-Z0-9._-]+", slug):
        raise ValueError("Identifiant de série invalide")
    setup = a.setup
    trials = []
    for e in a.entries:
        n = e.mission
        breakdown = result.get("breakdown", {}).get(e.source_sha256, {})
        trials.append(
            dict(
                n=n,
                seed=e.seed,
                success=e.success,
                status=e.status,
                points=breakdown.get("points"),
                actions=e.actions,
                seconds=e.seconds,
                wall=e.wall_seconds,
                sim=e.sim_seconds,
                collisions=e.collisions,
                episodes=breakdown.get("episodes"),
                inputs=e.input_tokens,
                outputs=e.output_tokens,
                cost=e.cost_usd,
            )
        )
    return dict(
        id=slug,
        version=version,
        rubric=result.get("rubric", version),
        seeds=a.seeds,
        date=a.campaign_date.isoformat(),
        model=setup.model,
        agent=setup.agent,
        level=setup.level,
        effort=setup.requested_effort,
        expected=result["expected"],
        scored=result["scored"],
        successes=result["successes"],
        score=result["score"],
        axes=result["axes"] if result["score"] is not None else {},
        trials=trials,
    )


def read_series() -> list[Row]:
    rows = []
    for f in sorted(Path("experiments").glob("*/trials.json")):
        raw = read(f)
        if raw.get("version") != ACTIVE:
            continue
        a = Archive.model_validate_json(f.read_bytes())
        if json.loads(render([a])["score.json"]) != read(f.with_name("score.json")):
            raise ValueError(f"Score non reproductible {f}")
        rows.append(series(a, f.parent.name))
    if len({s["id"] for s in rows}) != len(rows):
        raise ValueError("Identifiants de série en double")
    return rows
