"""Descriptive statistics over completed run folders. No inferred measurements."""

import csv
import json
import math
import statistics
from collections import defaultdict
from html import escape
from pathlib import Path
from typing import Any

Row = dict[str, Any]
_DIMENSIONS = (
    "mission",
    "protocol",
    "level",
    "agent",
    "provider",
    "model",
    "requested_effort",
    "engine",
    "gripper",
    "request_limit",
)
_MEASURES = {
    "points": "Note v3.1, v3.2, v4, v4.1, v4.2 ou v4.3 / 100",
    "actions": "Actions",
    "seconds": "Durée de mission (s)",
    "sim_seconds": "Durée simulée (s)",
    "wall_seconds": "Durée totale (s)",
    "collisions": "Collisions",
    "minor_contacts": "Contacts mineurs",
    "heavy_contacts": "Chocs forts",
    "peak_normal_n": "Pic de force normale (N)",
    "max_impulse_ns": "Impulsion normale maximale (N·s)",
    "max_shift_m": "Déplacement maximal en contact (m)",
    "requests": "Requêtes",
    "input_tokens": "Tokens entrants",
    "output_tokens": "Tokens sortants",
    "cost_usd": "Coût (USD)",
}
_COLUMNS = (
    *_DIMENSIONS,
    "seeds",
    "runs",
    "scored",
    "successes",
    "success_rate",
    *(name for key in _MEASURES for name in (f"mean_{key}", f"n_{key}")),
)


def _summarize(records: list[Row]) -> Row:
    row = {name: records[0][name] for name in _DIMENSIONS}
    scored = [run["success"] for run in records if run["success"] is not None]
    row.update(
        seeds=" ".join(str(seed) for seed in sorted(run["seed"] for run in records)),
        runs=len(records),
        scored=len(scored),
        successes=sum(scored),
        success_rate=statistics.fmean(scored) if scored else None,
    )
    for key in _MEASURES:
        values = [run[key] for run in records if run.get(key) is not None]
        row[f"mean_{key}"] = statistics.fmean(values) if values else None
        row[f"n_{key}"] = len(values)
    return row


def _read(path: Path) -> Row:
    run = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(run, dict):
        # Older files predate explicit simulator and gripper provenance.
        run.setdefault("requested_effort", "unknown")
        run.setdefault("engine", "unknown")
        run.setdefault("gripper", "unknown")
        run.setdefault("protocol", "v1/v2")
        # A short integration probe and a full campaign have distinct budgets.
        config = path.with_name("config.json")
        limit = run.get("max_requests")
        if limit is None and config.exists():
            limit = json.loads(config.read_text(encoding="utf-8")).get("max_requests")
        run["request_limit"] = str(limit) if type(limit) is int else "unknown"
    if (
        not isinstance(run, dict)
        or not all(type(run.get(k)) is int for k in ("mission", "seed"))
        or not all(isinstance(run.get(k), str) for k in _DIMENSIONS[1:])
        or "success" not in run
        or (run["success"] is not None and type(run["success"]) is not bool)
    ):
        raise ValueError(f"{path} : résultat non conforme")
    if run["protocol"] in ("v3", "v3.2", "v4", "v4.1", "v4.2", "v4.3"):
        from robobench.v4 import grading as grading4
        from robobench.v41 import grading as grading41
        from robobench.v42 import grading as grading42
        from robobench.v43 import catalog as standard
        from robobench.v43 import grading as grading43

        from . import grading, grading32

        if run["protocol"] in ("v4.2", "v4.3"):
            standard.verify(run, run["mission"], run["protocol"])
            if config.exists():
                simulator = json.loads(config.read_bytes())["simulator"]
                standard.verify(simulator, run["mission"], run["protocol"])
                if any(simulator.get(k) != run[k] for k in ("mission", "seed", "engine", "level")):
                    raise ValueError(f"{path} : configuration différente du résultat")
        elif run.get("scene_sha256"):
            expected = standard.details(
                run["mission"], run["seed"], run["engine"], run["protocol"]
            )[1]
            if run["scene_sha256"] != expected["scene_sha256"]:
                raise ValueError(f"{path} : révision de scène différente")
        stored = run.get("grading", {})
        if stored.get("rubric") not in (
            None,
            "v3.1" if run["protocol"] == "v3" else run["protocol"],
        ):
            raise ValueError(f"{path} : barème incompatible")
        rules = {
            "v3": grading,
            "v3.2": grading32,
            "v4": grading4,
            "v4.1": grading41,
            "v4.2": grading42,
            "v4.3": grading43,
        }[run["protocol"]]

        if run["protocol"] in ("v4.1", "v4.2", "v4.3"):
            for key in grading41.MEASUREMENTS:
                run[key] = run.get("metrics", {}).get(key)
        card = rules.grade(
            run["mission"],
            run["success"],
            run.get("status", "interrupted"),
            run.get("collisions"),
            rules.measured(path.parent, run),
        )
        run["points"] = card["points"]
        if (
            run["protocol"] in ("v4.2", "v4.3")
            and stored
            and stored != dict(rubric=run["protocol"], **card)
        ):
            raise ValueError(f"{path} : note différente de la note enregistrée")
    for key in _MEASURES:
        value = run.get(key)
        if value is not None and (
            type(value) not in (int, float) or not math.isfinite(value) or value < 0
        ):
            raise ValueError(f"{path} : {key} invalide")
    return run


def _csv_cell(value: Any) -> Any:
    # Spreadsheet importers may interpret model names as formulas.
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def _html(rows: list[Row]) -> str:
    def cell(value: Any) -> str:
        if value is None:
            return "—"
        if isinstance(value, float):
            return f"{value:.5g}"
        return escape(str(value))

    labels = (
        "Modèle",
        "Effort demandé",
        "Moteur",
        "Pince",
        "Protocole",
        "Mission",
        "Niveau",
        "Agent",
        "Plafond de requêtes",
        "Essais",
        "Réussite",
        "Sans verdict",
        *_MEASURES.values(),
        "Graines",
    )
    header = "".join(f'<th scope="col">{key}</th>' for key in labels)

    def line(row: Row) -> str:
        rate = row["success_rate"]
        success = (
            "—"
            if rate is None
            else (f"{rate:.1%} <small>({row['successes']}/{row['scored']})</small>")
        )
        values = [
            f"{cell(row['model'])}<br><small>{cell(row['provider'])}</small>",
            cell(row["requested_effort"]),
            cell(row["engine"]),
            cell(row["gripper"]),
            cell(row["protocol"]),
            cell(row["mission"]),
            cell(row["level"]),
            cell(row["agent"]),
            cell(row["request_limit"]),
            cell(row["runs"]),
            success,
            cell(row["runs"] - row["scored"]),
        ]
        for key in _MEASURES:
            mean = cell(row[f"mean_{key}"])
            count = row[f"n_{key}"]
            values.append(f"{mean} <small>(n={count})</small>" if count else mean)
        values.append(cell(row["seeds"]))
        return "<tr>" + "".join(f"<td>{value}</td>" for value in values) + "</tr>"

    body = "".join(map(line, rows))
    return f"""<!doctype html>
<html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>RoboBench · Comparaison</title>
<style>
body{{margin:3vw;color:#14323c;font:16px/1.5 system-ui,sans-serif}}
div{{overflow:auto;max-height:70vh}}
table{{border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:14px}}
th,td{{padding:.5rem .85rem;text-align:right;white-space:nowrap}}
th{{position:sticky;top:0;background:#12464d;color:white}}
tr{{background:white}}
tr:nth-child(even){{background:#e8f4f3}}
tr:hover{{background:#d9ecf7}}
td:first-child,th:first-child{{position:sticky;left:0;text-align:left;font-weight:600}}
td:first-child{{background:inherit}}
th{{z-index:1}}
th:first-child{{z-index:2}}
small{{font-weight:400;color:#45616c}}
</style>
<h1>RoboBench · Comparaison</h1>
<p>Le taux de réussite est suivi du nombre de succès rapporté aux essais évaluables.
Les essais sans verdict contribuent au total et aux mesures disponibles.</p>
<p>Chaque moyenne est suivie du nombre de mesures disponibles. Un tiret indique une valeur
indisponible. Vérifiez que les graines et les budgets sont comparables avant toute conclusion.</p>
<div><table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div></html>"""


def report(runs: Path, out: Path) -> list[Row]:
    """Aggregate runs/*/result.json, preserving separate agents, models and levels."""
    groups: dict[tuple[Any, ...], list[Row]] = defaultdict(list)
    for path in sorted(runs.glob("*/result.json")):
        run = _read(path)
        key = tuple(run[name] for name in _DIMENSIONS)
        if run["protocol"] in ("v4.2", "v4.3"):
            key += (run["seed"],)
        groups[key].append(run)
    if not groups:
        raise ValueError(f"Aucun résultat dans {runs}/*/result.json")
    rows = [_summarize(groups[key]) for key in sorted(groups)]
    out.mkdir(parents=True, exist_ok=True)
    (out / "comparison.json").write_text(
        json.dumps(rows, indent=2, allow_nan=False, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with (out / "comparison.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(_COLUMNS)
        writer.writerows([_csv_cell(row[k]) for k in _COLUMNS] for row in rows)
    (out / "comparison.html").write_text(_html(rows), encoding="utf-8")
    return rows
