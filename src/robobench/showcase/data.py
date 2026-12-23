"""Build the display data from official archives. Never export raw run files."""

import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from robobench.science.archive import Archive, collect, protocol_id, scores
from robobench.science.scorecard import render

from .media import OLD, REPORTS, V4, digest, read

Row = dict[str, Any]


def series(a: Archive, slug: str, clips: Row, local: dict[int, str] | None = None) -> Row:
    result = scores(a)
    version = a.version.removeprefix("robobench-")
    current = protocol_id(a.version) == a.protocol_sha256
    if not re.fullmatch(r"[a-zA-Z0-9._-]+", slug):
        raise ValueError("Identifiant de série invalide")
    if not current and (version, slug) != ("v2", "2026-12-19-astra-chambre-c42"):
        raise ValueError(f"Protocole modifié {slug}")
    setup = a.setup
    trials = []
    for e in a.entries:
        n = e.mission
        title = None
        vid = ""
        note = ""
        if slug == "2026-12-19-astra-chambre-c42":
            title = "Ranger la chambre"
            vid = "astra2-20"
            note = "Huit objets rangés. Le juge d’origine a signalé huit dommages. La relecture corrigée en retient un seul. Le verdict archivé est conservé."
        elif version == "v3" and slug in ("2026-12-19-pilote-v3-astra", "2026-12-20-lot2-astra"):
            vid = f"astra3-{n}"
            title = OLD.get(n)
        elif local:
            vid = f"astra4-{n}"
            note = local[n]
        breakdown = result.get("breakdown", {}).get(e.source_sha256, {})
        trials.append(
            dict(
                n=n,
                seed=e.seed,
                title=title,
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
                note=note,
                video=vid if vid in clips else None,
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
        score=result["score"] if current else None,
        axes=result["axes"] if current and result["score"] is not None else {},
        historical=not current,
        local=local is not None,
        trials=trials,
    )


def read_series(clips: Row) -> list[Row]:
    rows = []
    for f in sorted(Path("experiments").rglob("trials.json")):
        a = Archive.model_validate_json(f.read_bytes())
        if json.loads(render([a])["score.json"]) != read(f.with_name("score.json")):
            raise ValueError(f"Score non reproductible {f}")
        slug = f.parent.parent.name if f.parent.name == "notation" else f.parent.name
        rows.append(series(a, slug, clips))
    root = Path("runs/v4-astra-high-c42")
    summary = REPORTS / "v4-astra" / "summary.json"
    if root.exists() and summary.exists():
        notes = {}
        for item in read(summary):
            n = item["mission"]
            (result,) = (root / f"m{n}").glob("*/result.json")
            receipt = read(summary.with_name(f"{n}-receipt.json"))
            raw = read(result)
            if (
                receipt["result"] != digest(result)
                or raw["grading"]["points"] != item["note"]
                or raw["actions"] != item["actions"]
                or raw["collisions"] != item["collisions"]
            ):
                raise ValueError(f"Essai v4 incompatible {n}")
            notes[n] = item["details"]
        run = collect(
            [root / f"m{n}" for n in V4], [42], 1, date(2026, 12, 20), "unknown", "robobench-v4"
        )
        rows.append(series(run, "v4-astra-high-c42", clips, notes))
    if len({s["id"] for s in rows}) != len(rows):
        raise ValueError("Identifiants de série en double")
    return rows
