"""Public v1 records. Never serialize private result/config dictionaries directly."""

import hashlib
import json
import re
from collections import Counter
from dataclasses import asdict
from datetime import date
from pathlib import Path
from statistics import fmean
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .missions import MISSIONS

# Frozen scoring scope. Do not silently include future missions in historical scores.
TASKS = tuple(range(1, 11))
SKILLS = {
    "Perception": (1, 2),
    "Navigation": (3, 4),
    "Localisation": (5, 10),
    "Manipulation": (6, 7),
    "Rangement et transport": (8, 9),
}
AXES = (*SKILLS, "Sans collision", "Marge en actions", "Marge en temps")
MEASURES = {
    "tables_visited",
    "early_finish",
    "displacement_m",
    "error_m",
    "drift_m",
    "lift_m",
    "held_contact",
    "released",
    "offset_m",
    "peak_lift_m",
    "lifted_in_contact",
    "sorted_cubes",
    "edge_distance_m",
    "heading_error_deg",
    "stopped",
}
type Row = dict[str, Any]
Count = Annotated[int, Field(ge=0)]
Positive = Annotated[int, Field(gt=0)]
Duration = Annotated[float, Field(ge=0)]
Tag = Annotated[str, Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._:/-]{0,95}$")]
Digest = Annotated[str, Field(pattern="^[0-9a-f]{64}$")]


class Record(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, allow_inf_nan=False, hide_input_in_errors=True
    )


class Setup(Record):
    agent: Tag
    provider: Tag
    model: Tag
    requested_effort: Tag
    engine: Literal["mujoco", "isaac"]
    engine_version: Tag
    gripper: Tag
    assets_revision: Tag
    level: Literal["A", "B", "C"]
    tools_sha256: Digest
    prompt_sha256: Digest | None
    max_requests: Positive | None
    max_tokens: Positive | None
    stream: bool | None
    protocol: Tag | None

    @model_validator(mode="after")
    def public_labels(self) -> Self:
        for value in self.model_dump().values():
            if isinstance(value, str) and re.search(
                r"://|^(?:sk-|gh[pousr]_|github_pat_|AKIA|Bearer)", value, re.I
            ):
                raise ValueError("Identifiant public à contrôler")
        return self

    def conditions(self) -> Row:
        return self.model_dump(exclude={"model", "provider", "requested_effort", "protocol"})


class Entry(Record):
    source_sha256: Digest
    mission: Annotated[int, Field(ge=1, le=10)]
    seed: int
    success: bool | None
    status: Literal[
        "finished", "abandoned", "budget", "provider_error", "observation_error", "interrupted"
    ]
    actions: Count | None
    seconds: Duration | None
    sim_seconds: Duration | None
    wall_seconds: Duration | None
    collisions: Count | None
    requests: Count | None
    input_tokens: Count | None
    output_tokens: Count | None
    cost_usd: Duration | None
    metrics: dict[str, float | int | bool]

    @model_validator(mode="after")
    def check_result(self) -> Self:
        if set(self.metrics) - MEASURES:
            raise ValueError("Métrique hors protocole")
        if self.success is True and self.status != "finished":
            raise ValueError("Réussite sans réponse finale")
        if (
            self.status in {"provider_error", "observation_error", "interrupted"}
            and self.success is not None
        ):
            raise ValueError("Erreur technique avec verdict")
        if self.actions is not None and self.actions > MISSIONS[self.mission].max_actions:
            raise ValueError("Budget d’actions incohérent")
        return self


def digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
    ).hexdigest()


def protocol_id() -> str:
    return digest([asdict(MISSIONS[i]) for i in TASKS])


class Archive(Record):
    version: Literal["robobench-v1"]
    campaign_date: date
    revision: Annotated[str, Field(pattern=r"^(?:[0-9a-f]{7,40}|unknown)$")]
    protocol_sha256: Digest
    setup: Setup
    seeds: list[int]
    repeat: Positive
    entries: list[Entry]

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if self.protocol_sha256 != protocol_id():
            raise ValueError("Version des missions différente")
        if not self.entries or not self.seeds or self.seeds != sorted(set(self.seeds)):
            raise ValueError("Essais requis et graines distinctes en ordre croissant")
        if len({s.source_sha256 for s in self.entries}) != len(self.entries):
            raise ValueError("Résultat dupliqué")
        counts = Counter((s.mission, s.seed) for s in self.entries)
        if max(counts.values()) > self.repeat or any(seed not in self.seeds for _, seed in counts):
            raise ValueError("Résultats hors du plan de répétitions")
        return self


def trial(folder: Path) -> tuple[Setup, Entry]:
    raw = (folder / "result.json").read_bytes()
    result = json.loads(raw)
    config = json.loads((folder / "config.json").read_bytes())
    if not isinstance(result, dict) or not isinstance(config, dict):
        raise ValueError("Fichiers d’essai invalides")
    cfg = config["simulator"]
    settings = config["settings"]
    n = result["mission"]
    if n not in TASKS or config["task"] != asdict(MISSIONS[n]):
        raise ValueError("Consigne ou budget différent du protocole v1")
    for key in ("seed", "level", "engine", "gripper", "assets_revision", "engine_version"):
        if key not in cfg and key not in result:
            continue
        if result[key] != cfg[key]:
            raise ValueError(f"Paramètre incohérent {key}")
    if (
        not cfg.get("experiment")
        or cfg["scene"] != MISSIONS[n].scene
        or cfg["max_seconds"] != MISSIONS[n].max_seconds
        or cfg.get("disturb_at") != (30 if n == 10 else None)
    ):
        raise ValueError("Scène ou budget incompatible")
    for key in ("model", "provider", "agent", "requested_effort", "mission"):
        if key in settings and settings[key] != result.get(key):
            raise ValueError(f"Paramètre incohérent {key}")
    if "max_requests" in result and config.get("max_requests") != result["max_requests"]:
        raise ValueError("Plafond de requêtes incohérent")
    host = folder / "codex.json"
    prompt = json.loads(host.read_bytes()).get("prompt") if host.exists() else config.get("system")
    setup = Setup(
        agent=result["agent"],
        provider=result["provider"],
        model=result["model"],
        requested_effort=result.get("requested_effort", "unknown"),
        engine=cfg["engine"],
        engine_version=cfg.get("engine_version", "unknown"),
        gripper=cfg["gripper"],
        assets_revision=cfg.get("assets_revision", "unknown"),
        level=cfg["level"],
        tools_sha256=digest(config["tools"]),
        prompt_sha256=digest(prompt) if prompt else None,
        max_requests=config.get("max_requests"),
        max_tokens=settings.get("max_tokens"),
        stream=settings.get("stream"),
        protocol=settings.get("protocol"),
    )
    fields: Row = {
        k: result.get(k)
        for k in Entry.model_fields
        if k not in {"source_sha256", "metrics", "status"}
    }
    entry = Entry(
        **fields,
        source_sha256=hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest(),
        metrics={k: v for k, v in result.get("metrics", {}).items() if k in MEASURES},
        status=result.get("status", "interrupted"),
    )
    return setup, entry


def collect(roots: list[Path], seeds: list[int], repeat: int, day: date, revision: str) -> Archive:
    """Choose declared seeds only. Keep failures, duplicates and mixed budgets visible."""
    entries = []
    setup = None
    for root in roots:
        folders = sorted(
            {p.parent for pattern in ("*/config.json", "*/result.json") for p in root.glob(pattern)}
        )
        if not folders:
            raise ValueError(f"Aucun essai dans {root}")
        for folder in folders:
            if not all((folder / f).is_file() for f in ("config.json", "result.json")):
                raise ValueError(f"Dossier d’essai incomplet {folder}")
            candidate, entry = trial(folder)
            if entry.seed not in seeds:
                continue
            if setup is not None and candidate != setup:
                raise ValueError("Séparer les modèles, efforts, interventions et budgets par série")
            setup = candidate
            entries.append(entry)
    if setup is None:
        raise ValueError("Aucun essai pour les graines demandées")
    return Archive(
        version="robobench-v1",
        campaign_date=day,
        revision=revision,
        protocol_sha256=protocol_id(),
        setup=setup,
        seeds=sorted(seeds),
        repeat=repeat,
        entries=sorted(entries, key=lambda r: (r.mission, r.seed, r.source_sha256)),
    )


def scores(a: Archive) -> Row:
    records = a.entries
    expected = len(TASKS) * len(a.seeds) * a.repeat
    scored = sum(r.success is not None for r in records)
    complete = scored == expected
    by_mission = {n: [r for r in records if r.mission == n] for n in TASKS}
    rates = {
        n: 100 * fmean(int(bool(r.success)) for r in group)
        for n, group in by_mission.items()
        if len(group) == len(a.seeds) * a.repeat and all(r.success is not None for r in group)
    }
    axes: dict[str, float | None] = dict.fromkeys(AXES)
    if complete:
        for key, pair in SKILLS.items():
            axes[key] = fmean(rates[n] for n in pair)
        if all(r.collisions is not None for r in records):
            axes["Sans collision"] = 100 * fmean(
                int(bool(r.success) and r.collisions == 0) for r in records
            )
        for metric, field, budget in (
            ("Marge en actions", "actions", "max_actions"),
            ("Marge en temps", "seconds", "max_seconds"),
        ):
            if all(getattr(r, field) is not None for r in records):
                axes[metric] = 100 * fmean(
                    max(0.0, 1 - getattr(r, field) / getattr(MISSIONS[r.mission], budget))
                    if r.success
                    else 0.0
                    for r in records
                )
    return dict(
        expected=expected,
        observed=len(records),
        scored=scored,
        successes=sum(r.success is True for r in records),
        unscored=len(records) - scored,
        score=fmean(rates.values()) if complete else None,
        axes=axes,
        missions={
            str(n): dict(
                observed=len(group),
                successes=sum(r.success is True for r in group),
                rate=rates.get(n),
            )
            for n, group in by_mission.items()
        },
    )
