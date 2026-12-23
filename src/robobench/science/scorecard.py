"""Reproducible, dependency-free rendering of public metrics."""

import json
import math
from html import escape
from pathlib import Path

from .archive import Archive, Row, scores

COLORS = ("#087871", "#cc5427", "#4d5ac4", "#8b3c86", "#77581e", "#29759e")
NAMES = (
    "Mobilier",
    "Objets rouges",
    "Inventaire",
    "Approche",
    "Localisation",
    "Saisie",
    "Empilage",
    "Transport",
    "Tri",
    "Relocalisation",
)
NAMES_V2 = (
    *NAMES,
    "Passage entre deux parois",
    "Prise en angle",
    "Niche",
    "Contournement du montant",
    "Objet sous un meuble",
    "Voisins fragiles",
    "Dépilement",
    "Lecture des étiquettes",
    "Petit rangement",
    "Rangement de la chambre",
)
NAMES_V3 = (
    *NAMES_V2[:-1],
    "Pépinière",
    "Dévracage",
    "Café pour deux",
    NAMES_V2[-1],
    "Chambre habitée",
    "Préparation de commandes",
    "Palette de tournée",
    "Récolte",
    "Atelier",
    "Mur de tétriminos",
)


def number(x: float | None) -> str:
    return "—" if x is None else f"{x:.1f}".removesuffix(".0").replace(".", ",")


def label(a: Archive) -> str:
    effort = a.setup.requested_effort
    return a.setup.model + " · " + ("effort inconnu" if effort == "unknown" else effort)


def radar(series: list[Archive], results: list[Row]) -> str:
    first = series[0]
    v2 = first.version != "robobench-v1"
    axes = list(results[0]["axes"])
    count = "douze" if v2 else "huit"

    def point(axis: int, value: float) -> tuple[float, float]:
        theta = 2 * math.pi * axis / len(axes)
        radius = 1.65 if v2 else 1.77
        return 355 + radius * value * math.sin(theta), 316 - radius * value * math.cos(theta)

    def shape(values: list[float]) -> str:
        return " ".join("{:.2f},{:.2f}".format(*point(i, x)) for i, x in enumerate(values))

    def text(
        x: float,
        y: float,
        s: str,
        size: int = 16,
        align: str = "start",
        color: str = "#142f3e",
        weight: int = 500,
    ) -> str:
        return f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{align}" fill="{color}" font-weight="{weight}">{escape(s)}</text>'

    seeds = f"Graine {first.seeds[0]}" if len(first.seeds) == 1 else f"{len(first.seeds)} graines"
    repeats = "1 répétition" if first.repeat == 1 else f"{first.repeat} répétitions"
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="620" viewBox="0 0 1120 620" font-family="DejaVu Sans, Arial, sans-serif">',
        f"<title>RoboBench · Profil sur {count} axes, en points sur 100</title>",
        '<rect width="1120" height="620" rx="18" fill="#f3f7f7"/>',
        '<rect x="705" y="24" width="391" height="572" rx="14" fill="#fff"/>',
        text(
            32,
            43,
            "ROBOBENCH   /   " + results[0].get("rubric", first.version[-2:]).upper(),
            17,
            color="#087871",
            weight=700,
        ),
        text(
            675,
            43,
            f"Niveau {first.setup.level}  ·  {seeds}  ·  {repeats}",
            14,
            "end",
        ),
    ]
    for ring in [25, 50, 75, 100]:
        svg.append(
            f'<polygon points="{shape([ring] * len(axes))}" fill="none" stroke="#b3c7c9" stroke-width="1.25"/>'
        )
    for i, axis in enumerate(axes):
        x, y = point(i, 100)
        svg.append(f'<path d="M355 316 L{x:.1f} {y:.1f}" stroke="#bfd0d1"/>')
        x, y = point(i, 112)
        half = len(axes) // 2
        anchor = "middle" if i % half == 0 else ("start" if i < half else "end")
        svg.append(text(x, y + 5, axis, 14 if v2 else 15, anchor, weight=700))

    for j, r in enumerate(results):
        vals = [r["axes"][axis] for axis in axes]
        color = COLORS[j]
        dash = ["none", "10 4", "3 4", "10 4 2 4", "15 6", "6 2"][j]
        svg.append(
            f'<polygon points="{shape(vals)}" fill="{color}" fill-opacity=".09" stroke="{color}" stroke-width="3" stroke-dasharray="{dash}"/>'
        )
        for i, v in enumerate(vals):
            x, y = point(i, v)
            svg.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" stroke="white" stroke-width="1.5" fill="{color}"/>'
            )
    for n in (25, 50, 75):
        svg.append(text(347, point(0, n)[1] + 4, str(n), 12, "end", "#4b6770"))
    svg.append(
        text(
            355,
            588,
            "Centre 0   ·   Bord 100   ·   Plus le score est élevé, mieux c’est",
            14,
            "middle",
        )
    )
    svg.append(text(731, 65, "SCORE GLOBAL", 15, color="#4b6770", weight=700))
    if len(series) == 1:
        svg.extend(
            [
                text(
                    731,
                    131,
                    number(results[0]["score"]) + " / 100",
                    44,
                    color=COLORS[0],
                    weight=700,
                ),
                text(731, 163, label(first)[:36], 16),
                text(
                    731,
                    190,
                    first.setup.agent[:28] + "  ·  " + first.setup.engine,
                    14,
                    color="#4b6770",
                ),
            ]
        )
        for i, (axis, val) in enumerate(results[0]["axes"].items()):
            y = 225 + 30 * i if v2 else 237 + 44 * i
            svg.extend(
                [
                    text(731, y, axis, 15),
                    text(1065, y, number(val), 16, "end", weight=700),
                    f'<rect x="731" y="{y + 9}" width="334" height="5" rx="2" fill="#e1eaea"/>',
                    f'<rect x="731" y="{y + 9}" width="{3.34 * val:.2f}" height="5" rx="2" fill="{COLORS[0]}"/>',
                ]
            )
    else:
        for i, (a, r) in enumerate(zip(series, results, strict=True)):
            y = 110 + 82 * i
            svg.append(text(731, y, label(a)[:36], 16, color=COLORS[i], weight=700))
            svg.append(text(731, y + 30, number(r["score"]) + " / 100", 22, weight=700))
    return "\n".join(svg + ["</svg>", ""])


def render(series: list[Archive]) -> dict[str, str]:
    if not 1 <= len(series) <= len(COLORS):
        raise ValueError("Choisir une à six séries")
    first = series[0]
    if any(
        a.version != first.version or a.protocol_sha256 != first.protocol_sha256 for a in series
    ):
        raise ValueError("Comparaison impossible entre protocoles différents")
    v2 = first.version != "robobench-v1"
    from robobench.v4.catalog import TITLES

    names = (
        tuple(TITLES.get(i, name) for i, name in enumerate(NAMES_V3, 1))
        if first.version in ("robobench-v4", "robobench-v4.1", "robobench-v4.2", "robobench-v4.3")
        else NAMES_V3
    )
    v3 = first.version in (
        "robobench-v3",
        "robobench-v3.2",
        "robobench-v4",
        "robobench-v4.1",
        "robobench-v4.2",
        "robobench-v4.3",
    )
    setup = first.setup
    results = [scores(a) for a in series]
    if len(series) > 1:
        if len(set(map(label, series))) != len(series):
            raise ValueError("Séries portant le même libellé")
        for a, r in zip(series, results, strict=True):
            if (
                a.setup.conditions() != setup.conditions()
                or a.seeds != first.seeds
                or a.repeat != first.repeat
                or r["score"] is None
            ):
                raise ValueError(
                    "Comparaison impossible, conditions différentes ou série incomplète"
                )
            if a.setup.agent == "native/codex" and a.setup.requested_effort == "unknown":
                raise ValueError("L’effort historique inconnu reste hors comparatif Codex")
    data = [
        {
            "setup": a.setup.model_dump(),
            "archive_date": a.campaign_date.isoformat(),
            "revision": a.revision,
            **r,
        }
        for a, r in zip(series, results, strict=True)
    ]
    payload = {
        "version": first.version,
        "protocol_sha256": first.protocol_sha256,
        "seeds": first.seeds,
        "repeat": first.repeat,
        "series": data,
    }
    files = {
        "score.json": json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    }
    graded = "rubric" in results[0]
    lines = [
        "# RoboBench · Résultats " + results[0].get("rubric", first.version[-2:]),
        "",
        f"{setup.agent} · {setup.engine} · {setup.gripper} · Niveau {setup.level} · Graines {', '.join(map(str, first.seeds))} · Répétitions par graine {first.repeat}",
        "",
        "| Modèle et effort demandé | Score / 100 | Succès | Évalués / prévus | Sans verdict | Manquants |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for a, r in zip(series, results, strict=True):
        lines.append(
            f"| {label(a)} | **{number(r['score'])}** | {r['successes']} | {r['scored']} / {r['expected']} | {r['unscored']} | {r['expected'] - r['observed']} |"
        )
    if graded:
        lines += [
            "",
            "La note sur 100 tient compte de l’avancement et des incidents. Les succès correspondent au verdict strict. Un tiret indique une mesure absente ou un plan incomplet.",
        ]
        if len(series) == 1:
            lines += [
                "",
                "| Mission | Graine | Avancement | Épisodes | Contacts (−) | Chutes (−) | Incidents majeurs (−) | Note / 100 |",
                "|---|---:|---:|---:|---:|---:|---:|---:|",
            ]
            for entry in first.entries:
                c = results[0]["breakdown"][entry.source_sha256]
                progress = number(c["completion"] * 100) + " %" if "completion" in c else "—"
                row = [
                    f"{entry.mission} · {names[entry.mission - 1]}",
                    str(entry.seed),
                    progress,
                ]
                row.extend(
                    number(c.get(k))
                    for k in (
                        "episodes",
                        "contact_penalty",
                        "incident_penalty",
                        "major_penalty",
                        "points",
                    )
                )
                lines.append("| " + " | ".join(row) + " |")
    if all(None not in r["axes"].values() for r in results):
        files["radar.svg"] = radar(series, results)
        count = "douze" if v2 else "huit"
        lines += ["", f"![Profil des performances sur {count} axes](radar.svg)"]
    else:
        lines += [
            "",
            "Profil indisponible. Un tiret indique une mesure absente ou une couverture insuffisante.",
        ]

    def table(name: str, labels: list[str], values: list[list[float | None]]) -> None:
        lines.extend(
            [
                "",
                "| " + name + " | " + " | ".join(map(label, series)) + " |",
                "|---|" + "---:|" * len(series),
            ]
        )
        for i, key in enumerate(labels):
            lines.append(f"| {key} | " + " | ".join(number(v[i]) for v in values) + " |")

    axes = list(results[0]["axes"])
    table("Axe sur 100", axes, [[r["axes"][axis] for axis in axes] for r in results])
    if graded:
        table(
            "Note sur 100",
            [f"{i:02} · {name}" for i, name in enumerate(names, 1)],
            [[m["points"] for m in r["missions"].values()] for r in results],
        )
    table(
        "Réussite (%)",
        [
            f"{i:02} · {name}"
            for i, name in enumerate(names if v3 else NAMES_V2 if v2 else NAMES, 1)
        ],
        [[m["rate"] for m in r["missions"].values()] for r in results],
    )
    if v3:
        lines += [
            "",
            "Les 29 missions ont le même poids. Tout contact avec la personne annule la mission 24. Le profil présente neuf groupes de tâches, les réussites sans collision et les marges en actions et en temps, nulles en cas d’échec.",
        ]
    elif v2:
        lines += [
            "",
            "Le score global donne le même poids aux vingt missions. L’axe « Sans dommage » mesure les essais sans dommage détecté sur les missions 11 à 20, échecs compris. L’axe « Sans collision » mesure les réussites sans collision sur les vingt missions. Les marges expriment la part moyenne de budget restante, avec zéro en cas d’échec.",
        ]
    else:
        lines += [
            "",
            "Le score global donne le même poids aux dix missions. Les marges et contacts complètent le profil sans modifier le score. Les marges expriment la part moyenne de budget restante, avec zéro en cas d’échec.",
        ]
    lines += [
        "",
        "[Données du score](score.json)",
    ]
    files["README.md"] = "\n".join(lines) + "\n"
    return files


def write(out: Path, files: dict[str, str], check: bool = False) -> None:
    if check:
        for name, value in files.items():
            if (out / name).read_text(encoding="utf-8") != value:
                raise ValueError(f"Fichier différent du recalcul {out / name}")
        if (out / "radar.svg").exists() and "radar.svg" not in files:
            raise ValueError("Radar inattendu")
        return
    if out.exists() and any(out.iterdir()):
        raise ValueError("Choisir un nouveau répertoire de résultats")
    out.mkdir(exist_ok=True, parents=True)
    for name, value in files.items():
        (out / name).write_text(value, encoding="utf-8", newline="\n")
