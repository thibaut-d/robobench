"""Versioned public records. Never serialize private result/config dictionaries directly."""

import hashlib
import json
import re
from collections import Counter
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, model_validator

from robobench import protocol32
from robobench.v3.catalog import CATALOG, MODULES
from robobench.v4 import catalog as v4
from robobench.v4 import grading as grading4
from robobench.v41 import catalog as v41
from robobench.v41 import grading as grading41
from robobench.v42 import catalog as v42
from robobench.v42 import grading as grading42
from robobench.v43 import catalog as v43
from robobench.v43 import grading as grading43
from robobench.v43.catalog import details

from . import grading, grading32
from .missions import MISSIONS

# Frozen scoring scope. Do not silently include future missions in historical scores.
type Version = Literal[
    "robobench-v1",
    "robobench-v2",
    "robobench-v3",
    "robobench-v3.2",
    "robobench-v4",
    "robobench-v4.1",
    "robobench-v4.2",
    "robobench-v4.3",
]
TASKS = tuple(range(1, 11))
TASKS_V2 = tuple(range(1, 21))
VARIANTS = (42, 43)
# Recorded with the original impulse rule. Read-only compatibility for archived
# measurements. New collection and comparison still require identical protocols.
HISTORICAL_V2 = {
    (
        "abf2d44865c3b93352a1e9fd3cc2ebec6d72f73f",
        "1fef6ef65520968e0ca342a3dd5ea02960c8fcdd29c655680d7bc491a62b41b2",
    ),
    (
        "390abc1e4740b3ed129c4f7d510d347f7a51352d",
        "778f4728131fe15fa3feb5950268b96e76235dca85ce466c1058cc7227bab285",
    ),
}
SKILLS = {
    "Perception": (1, 2),
    "Navigation": (3, 4),
    "Localisation": (5, 10),
    "Manipulation": (6, 7),
    "Rangement et transport": (8, 9),
}
AXES = (*SKILLS, "Sans collision", "Marge en actions", "Marge en temps")
SKILLS_V2 = {
    **SKILLS,
    "Accès contraint": (11, 12, 13, 14, 15),
    "Prises délicates": (16, 17),
    "Tri par étiquette": (18, 19, 20),
}
AXES_V2 = (*SKILLS_V2, "Sans dommage", "Sans collision", "Marge en actions", "Marge en temps")
SKILLS_V3 = {
    "Perception": (1, 2, 5),
    "Navigation": (3, 4, 8),
    "Manipulation": (6, 7, 9),
    "Accès contraint": (11, 12, 13, 14, 15),
    "Prises délicates": (16, 17, 27),
    "Tri et rangement": (18, 19, 23),
    "Disposition": (20, 22, 29),
    "Manutention": (21, 25, 26),
    "Adaptation": (10, 24, 28),
}
AXES_V3 = (*SKILLS_V3, "Sans collision", "Marge en actions", "Marge en temps")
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
CHALLENGE_MEASURES = {
    "drift_m",
    "damaged",
    "forbidden_contacts",
    "drops",
    "sorted_cubes",
    "misplaced",
    "held_contact",
    "released",
    "lift_m",
    "protected_shift_m",
    "peak_impulse_ns",
}
ROOM_MEASURES = (CHALLENGE_MEASURES - {"sorted_cubes"}) | {"sorted_objects"}
V3_MEASURES = {
    20: {
        "pitch_error_m",
        "offset_error_m",
        "protected_shift_m",
        "stem_contacts",
        "upright",
        "drift_m",
        "stable",
        "fallen",
    },
    21: {"loaded", "returned_to_tray", "double_grasps", "regrasps", "drift_m", "stable", "fallen"},
    22: {"correct_places", "loaded_distance_m", "drift_m", "stable", "fallen"},
    23: ROOM_MEASURES,
    24: ROOM_MEASURES
    | {
        "invalid",
        "deposited",
        "human_hit",
        "minimum_gap_m",
        "returned",
        "blocked_s",
        "release_s",
        "pickup_delay_s",
        "observed_change",
    },
    25: {
        "packed",
        "available",
        "priority_first",
        "stock_report_correct",
        "blocker_returned",
        "fragile_loaded",
        "vial_tilted",
        "compound_picks",
        "early_pivot",
        "loaded_distance_m",
        "drift_m",
        "stable",
        "fallen",
    },
    26: {
        "delivery_ok",
        "loaded",
        "braked",
        "stroke_m",
        "first_handled",
        "regrasps",
        "transport_drift_m",
        "remaining_shift_m",
        "violation",
    },
    27: {
        "ripe_grasps",
        "packed",
        "cut",
        "cycles",
        "off_target",
        "torn",
        "peak_cut_n",
        "peak_grip_n",
        "peak_stem_n",
        "dropped",
        "plant_hit",
    },
    28: {"accepted", "isolated", "violation", "regrasps", "delivery_ok"},
    29: {"cells", "stable_seconds", "max_error_mm", "stable_peak_mm", "collapses", "regrips"},
}


def _measures(mission: int) -> set[str]:
    if mission in TASKS:
        return MEASURES
    return ROOM_MEASURES if mission == 20 else CHALLENGE_MEASURES


def _allowed(n: int, v3: bool) -> set[str]:
    if not v3:
        return _measures(n)
    return (V3_MEASURES[n] if n >= 20 else _measures(n)) | grading.EVIDENCE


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
    mission: Annotated[int, Field(ge=1, le=20)]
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
        v3 = isinstance(self, EntryV3)
        latest = isinstance(self, EntryV3) and self.protocol in ("v4", "v4.1", "v4.2", "v4.3")
        modern = isinstance(self, EntryV3) and self.protocol in (
            "v3.2",
            "v4",
            "v4.1",
            "v4.2",
            "v4.3",
        )
        allowed = (
            grading32.MEASURES if modern and self.mission == 22 else _allowed(self.mission, v3)
        )
        if isinstance(self, EntryV3) and self.protocol in ("v4.2", "v4.3"):
            ruleset = grading43 if self.protocol == "v4.3" else grading42
            allowed = allowed | ruleset.ADDITIONAL.get(self.mission, set())
            if self.protocol == "v4.3" and self.mission in (24, 27, 29):
                note = grading43.grade(
                    self.mission, self.success, self.status, self.collisions, self.metrics
                )
                if self.success and (self.metrics.get("human_hit") or note["points"] is None):
                    raise ValueError("Preuves de réussite incomplètes")
            if (
                self.success
                and self.mission == 24
                and self.metrics.get("observed_change") is not True
            ):
                raise ValueError("Changement non observé")
            if (
                self.success
                and self.mission == 10
                and not all(
                    self.metrics.get(k) is True for k in ("observed_before", "observed_after")
                )
            ):
                raise ValueError("Observation manquante")
        if latest and self.mission in v4.MODULES:
            assert isinstance(self, EntryV3)
            rules = {"v4": grading4, "v4.1": grading41, "v4.2": grading42, "v4.3": grading43}[
                self.protocol
            ]
            allowed = rules.allowed(self.mission)
            note = rules.grade(
                self.mission, self.success, self.status, self.collisions, self.metrics
            )
            if self.success and note["points"] != 100:
                raise ValueError("Mesures v4 absentes")
        if modern and self.mission == 22:
            note = grading32.grade(22, self.success, self.status, self.collisions, self.metrics)
            if self.success and note["points"] != 100:
                raise ValueError("Mesures du café absentes")
        if set(self.metrics) - allowed:
            raise ValueError("Métrique hors protocole")
        if v3:
            for key in ("handling_ok", "delivery_ok", "human_hit", "invalid"):
                if key in self.metrics and type(self.metrics[key]) is not bool:
                    raise ValueError(f"Indicateur invalide {key}")
            for key in (
                "contact_episodes",
                "extended_episodes",
                "ripe_grasps",
                "wall_pieces",
                "drops",
                "damaged",
                "forbidden_contacts",
                "collapses",
                "torn",
                "off_target",
                "stem_contacts",
            ):
                if key in self.metrics and (
                    type(self.metrics[key]) is not int or self.metrics[key] < 0
                ):
                    raise ValueError(f"Compteur invalide {key}")
        if v3 and self.mission in MODULES:
            if self.success and self.collisions != 0:
                raise ValueError("Réussite v3 sans preuve d'absence de collision")
            if (
                self.mission == 24
                and self.success
                and not (
                    self.metrics.get("human_hit") is False
                    and self.metrics.get("returned") is True
                    and self.metrics.get("deposited") is True
                    and self.metrics.get("damaged") == 0
                    and self.metrics.get("sorted_objects") == 8
                )
            ):
                raise ValueError("Sécurité ou rangement de la chambre habitée non démontré")
        elif self.mission not in TASKS:
            for name in (
                "damaged",
                "forbidden_contacts",
                "drops",
                "sorted_cubes",
                "sorted_objects",
                "misplaced",
            ):
                if name in self.metrics:
                    value = self.metrics[name]
                    if type(value) is not int or value < 0:
                        raise ValueError(f"Compteur invalide {name}")
            if self.success and self.metrics.get("damaged") != 0:
                raise ValueError("Réussite sans preuve d’absence de dommage")
            if self.success and (
                self.collisions
                or any(self.metrics.get(k) for k in ("forbidden_contacts", "drops", "misplaced"))
                or self.metrics.get("released") is False
                or self.metrics.get("held_contact") is False
            ):
                raise ValueError("Mesures physiques incompatibles avec une réussite")
        if self.success is True and self.status != "finished":
            raise ValueError("Réussite sans réponse finale")
        if (
            self.status in {"provider_error", "observation_error", "interrupted"}
            and self.success is not None
        ):
            raise ValueError("Erreur technique avec verdict")
        if (
            self.actions is not None
            and self.actions
            > (
                v4.CATALOG
                if latest
                else protocol32.CATALOG
                if modern
                else CATALOG
                if v3
                else MISSIONS
            )[self.mission].max_actions
        ):
            raise ValueError("Budget d’actions incohérent")
        return self


class EntryV3(Entry):
    protocol: Literal["v3", "v3.2", "v4", "v4.1", "v4.2", "v4.3"]
    mission: Annotated[int, Field(ge=1, le=29)]


def digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
    ).hexdigest()


def tasks(version: Version) -> tuple[int, ...]:
    if version == "robobench-v1":
        return TASKS
    if version == "robobench-v2":
        return TASKS_V2
    if version in (
        "robobench-v3",
        "robobench-v3.2",
        "robobench-v4",
        "robobench-v4.1",
        "robobench-v4.2",
        "robobench-v4.3",
    ):
        return tuple(CATALOG)
    raise ValueError("Version de protocole inconnue")


def protocol_id(version: Version = "robobench-v1", *, binary: bool = False) -> str:
    if version == "robobench-v4.3":
        return digest(
            (
                version,
                protocol_id("robobench-v4.2"),
                v43.revision(),
                [asdict(task) for task in v43.CATALOG.values()],
            )
        )
    if version == "robobench-v4.2":
        return digest(
            (
                version,
                protocol_id("robobench-v4.1"),
                v42.revision(),
                [asdict(task) for task in v42.CATALOG.values()],
            )
        )
    if version == "robobench-v4.1":
        return digest(
            (
                version,
                protocol_id("robobench-v4"),
                [details(n, s, "mujoco", "v4.1")[1] for n in v4.MODULES for s in VARIANTS],
                Path(grading41.__file__).read_text(encoding="utf-8"),
            )
        )
    if version == "robobench-v4":
        return digest(
            (
                version,
                protocol_id("robobench-v3.2"),
                [details(n, s, "mujoco", "v4")[1] for n in v4.MODULES for s in VARIANTS],
                Path(grading4.__file__).read_text(encoding="utf-8"),
            )
        )
    if version == "robobench-v3.2":
        return digest(
            (
                version,
                protocol_id("robobench-v3"),
                [details(22, seed, "mujoco", "v3.2")[1] for seed in VARIANTS],
                Path(grading32.__file__).read_text(encoding="utf-8"),
            )
        )
    if version == "robobench-v3":
        original = digest(
            dict(
                version=version,
                skills=SKILLS_V3,
                axes=AXES_V3,
                scenes=[
                    (n, seed, details(n, seed, "mujoco", "v3")[1]["scene_sha256"])
                    for n in CATALOG
                    for seed in VARIANTS
                ],
            )
        )
        if binary:
            return original
        return digest(
            (original, grading.RUBRIC, Path(grading.__file__).read_text(encoding="utf-8"))
        )
    definitions = [asdict(MISSIONS[i]) for i in tasks(version)]
    if version == "robobench-v1":
        return digest(definitions)
    from .challenges import fingerprint

    return digest(
        {
            "version": version,
            "missions": definitions,
            "skills": SKILLS_V2,
            "axes": AXES_V2,
            "scenes": [
                (n, seed, fingerprint(n, seed))
                for n in TASKS_V2
                if n not in TASKS
                for seed in VARIANTS
            ],
        }
    )


class Archive(Record):
    version: Version
    campaign_date: date
    revision: Annotated[str, Field(pattern=r"^(?:[0-9a-f]{7,40}|unknown)$")]
    protocol_sha256: Digest
    setup: Setup
    seeds: list[int]
    repeat: Positive
    entries: list[EntryV3 | Entry]
    _graded: bool = PrivateAttr(default=False)

    @property
    def graded(self) -> bool:
        return self._graded

    @model_validator(mode="after")
    def consistent(self) -> Self:
        historical = (
            self.version == "robobench-v2"
            and (self.revision, self.protocol_sha256) in HISTORICAL_V2
        )
        current = historical or self.protocol_sha256 == protocol_id(self.version)
        v3 = self.version in (
            "robobench-v3",
            "robobench-v3.2",
            "robobench-v4",
            "robobench-v4.1",
            "robobench-v4.2",
            "robobench-v4.3",
        )
        self._graded = v3 and current
        if self.version == "robobench-v3" and not current:
            historical = self.protocol_sha256 == protocol_id(self.version, binary=True)
        if not historical and not current:
            raise ValueError("Version des missions différente")
        if any(
            isinstance(s, EntryV3) != v3
            or (isinstance(s, EntryV3) and self.version != "robobench-" + s.protocol)
            for s in self.entries
        ):
            raise ValueError("Versions de protocole mélangées")
        if self.version != "robobench-v1" and (
            self.setup.engine != "mujoco" or not set(self.seeds).issubset(VARIANTS)
        ):
            raise ValueError("Le protocole exige MuJoCo et les graines 42 ou 43")
        if any(s.mission not in tasks(self.version) for s in self.entries):
            raise ValueError("Mission hors protocole")
        if self.version in ("robobench-v4.2", "robobench-v4.3") and len(self.seeds) != 1:
            raise ValueError("Le parcours standard utilise une seule graine par série")
        if not self.entries or not self.seeds or self.seeds != sorted(set(self.seeds)):
            raise ValueError("Essais requis et graines distinctes en ordre croissant")
        if len({s.source_sha256 for s in self.entries}) != len(self.entries):
            raise ValueError("Résultat dupliqué")
        counts = Counter((s.mission, s.seed) for s in self.entries)
        if max(counts.values()) > self.repeat or any(seed not in self.seeds for _, seed in counts):
            raise ValueError("Résultats hors du plan de répétitions")
        return self


def trial(folder: Path, version: Version = "robobench-v1") -> tuple[Setup, Entry]:
    raw = (folder / "result.json").read_bytes()
    result = json.loads(raw)
    config = json.loads((folder / "config.json").read_bytes())
    if not isinstance(result, dict) or not isinstance(config, dict):
        raise ValueError("Fichiers d’essai invalides")
    cfg = config["simulator"]
    latest = version in ("robobench-v4", "robobench-v4.1", "robobench-v4.2", "robobench-v4.3")
    rules = (
        grading43
        if version == "robobench-v4.3"
        else grading42
        if version == "robobench-v4.2"
        else grading41
        if version == "robobench-v4.1"
        else grading4
    )
    modern = latest or version == "robobench-v3.2"
    v3 = modern or version == "robobench-v3"
    protocol = version.removeprefix("robobench-") if latest else "v3.2" if modern else "v3"
    if any(
        (
            data.get("protocol") != protocol
            if v3
            else data.get("protocol") in ("v3", "v3.2", "v4", "v4.1", "v4.2", "v4.3")
        )
        for data in (cfg, result)
    ):
        raise ValueError("Versions de protocole mélangées")
    catalogue = (
        v43.CATALOG
        if version == "robobench-v4.3"
        else v42.CATALOG
        if version == "robobench-v4.2"
        else v41.CATALOG
        if version == "robobench-v4.1"
        else v4.CATALOG
        if latest
        else protocol32.CATALOG
        if modern
        else CATALOG
        if v3
        else MISSIONS
    )
    settings = config["settings"]
    n = result["mission"]
    if n not in tasks(version) or config["task"] != asdict(catalogue[n]):
        raise ValueError(f"Consigne ou budget différent du protocole {version}")
    if version in ("robobench-v4.2", "robobench-v4.3"):
        for data in (cfg, result):
            v43.verify(data, n, protocol)
        if cfg.get("mission") != n:
            raise ValueError("Mission du simulateur incohérente")
    if v3:
        expected = details(n, cfg["seed"], cfg["engine"], protocol)[1]["scene_sha256"]
        if any(data.get("scene_sha256") != expected for data in (cfg, result)):
            raise ValueError("Empreinte de scène v3 incohérente")
    elif n not in TASKS:
        from .challenges import fingerprint

        if cfg.get("scene_sha256") != result.get("scene_sha256") or cfg.get(
            "scene_sha256"
        ) != fingerprint(n, cfg["seed"]):
            raise ValueError("Empreinte de scène absente ou différente")
    for key in ("seed", "level", "engine", "gripper", "assets_revision", "engine_version"):
        if key not in cfg and key not in result:
            continue
        if result[key] != cfg[key]:
            raise ValueError(f"Paramètre incohérent {key}")
    if (
        not cfg.get("experiment")
        or cfg["scene"] != catalogue[n].scene
        or cfg["max_seconds"] != catalogue[n].max_seconds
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
    allowed = (
        rules.allowed(n)
        if latest and n in v4.MODULES
        else grading32.MEASURES
        if modern and n == 22
        else _allowed(n, v3)
    )
    if version in ("robobench-v4.2", "robobench-v4.3"):
        ruleset = grading43 if version == "robobench-v4.3" else grading42
        allowed = allowed | ruleset.ADDITIONAL.get(n, set())
    metrics = (
        (rules if latest else grading32 if modern else grading).measured(folder, result)
        if v3
        else result.get("metrics", {})
    )
    if version in ("robobench-v4.2", "robobench-v4.3") and result.get("grading") is not None:
        expected_card = rules.grade(
            n, result["success"], result["status"], result["collisions"], metrics
        )
        if result["grading"] != dict(rubric=rules.RUBRIC, **expected_card):
            raise ValueError("Note enregistrée incompatible avec les mesures")
    if v3:
        fields["protocol"] = protocol
    entry = (EntryV3 if v3 else Entry)(
        **fields,
        source_sha256=hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest(),
        metrics={k: v for k, v in metrics.items() if k in allowed and (not v3 or v is not None)},
        status=result.get("status", "interrupted"),
    )
    return setup, entry


def collect(
    roots: list[Path],
    seeds: list[int],
    repeat: int,
    day: date,
    revision: str,
    version: Version = "robobench-v1",
) -> Archive:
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
            candidate, entry = trial(folder, version)
            if entry.seed not in seeds:
                continue
            if setup is not None and candidate != setup:
                raise ValueError("Séparer les modèles, efforts, interventions et budgets par série")
            setup = candidate
            entries.append(entry)
    if setup is None:
        raise ValueError("Aucun essai pour les graines demandées")
    return Archive(
        version=version,
        campaign_date=day,
        revision=revision,
        protocol_sha256=protocol_id(version),
        setup=setup,
        seeds=sorted(seeds),
        repeat=repeat,
        entries=sorted(entries, key=lambda r: (r.mission, r.seed, r.source_sha256)),
    )


def scores(a: Archive) -> Row:
    from .frozen31 import scores as legacy

    if a.version == "robobench-v4.3":
        return grading43.scores(a)
    if a.version == "robobench-v4.2":
        return grading42.scores(a)
    if a.version == "robobench-v4.1":
        return grading41.scores(a)
    if a.version == "robobench-v4":
        return grading4.scores(a)
    if a.version != "robobench-v3.2":
        return legacy(a)
    return grading32.scores(a)
