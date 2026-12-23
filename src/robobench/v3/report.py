"""Local inspection sheet for the operator. Contains private scene information."""

import csv
import json
from html import escape
from pathlib import Path
from typing import Any

TITLES = {
    20: "Pépinière",
    21: "Dévracage",
    22: "Café pour deux",
    24: "Chambre habitée",
    25: "Préparation de commandes",
    26: "Palette de tournée",
    27: "Récolte en plein champ",
    28: "Atelier de petites séries",
    29: "Mur de tétriminos",
}


def write(out: Path, reports: list[dict[str, Any]]) -> None:
    standard = any(r["protocol"] in ("v4.2", "v4.3") for r in reports)
    if standard:
        from robobench.v43.catalog import verify

        if len({r["seed"] for r in reports}) != 1:
            raise ValueError("Graines différentes dans le parcours standard")
        for r in reports:
            verify(r, r["mission"], reports[0]["protocol"])
    fields = (
        "protocol",
        "mission",
        "seed",
        "success",
        "actions",
        "sim_seconds",
        "collisions",
        "wall_seconds",
        "scene_sha256",
        *(("revision_sha256",) if standard else ()),
        *(
            ("minor_contacts", "heavy_contacts", "peak_normal_n", "max_impulse_ns", "max_shift_m")
            if reports[0]["protocol"] in ("v4.1", "v4.2", "v4.3")
            else ()
        ),
    )
    with (out / "summary.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(reports)
    (out / "summary.json").write_text(
        json.dumps([{k: r.get(k) for k in fields} for r in reports], indent=2), encoding="utf-8"
    )
    rows = []
    cards = []
    for r in reports:
        n = int(r["mission"])
        from robobench.v4.catalog import TITLES as V4_TITLES

        title = (
            V4_TITLES.get(n, TITLES[n])
            if r["protocol"] in ("v4", "v4.1", "v4.2", "v4.3")
            else TITLES[n]
        )
        label = f"{n} · {title}"
        state = (
            "Erreur"
            if "error" in r
            else {True: "Réussite", False: "Échec", None: "Invalide"}[r["success"]]
        )
        values = [
            state,
            r.get("actions", "—"),
            round(r["sim_seconds"], 2) if "sim_seconds" in r else "—",
            r.get("collisions", "—"),
            round(r["wall_seconds"], 2),
        ]
        rows.append(
            f'<tr><th><a href="#m{n}">{label}</a></th>'
            + "".join(f"<td>{x}</td>" for x in values)
            + "</tr>"
        )
        images = []
        for path, caption in (
            (f"{n}-target.png", "Photo fournie avec la consigne"),
            (f"{n}-start-mast.png", "Mât au départ"),
            (f"{n}-end-overview.png", "Vue extérieure à la fin"),
            (f"{n}-end-mast.png", "Mât à la fin"),
            (f"{n}-start-overview.png", "Vue extérieure au départ"),
            *(
                (p.name, "Observation du parcours · commande " + p.stem.split("-")[-1])
                for p in sorted(out.glob(f"{n}-view-*.png"))
            ),
            (f"{n}-wall.png", "Mur après retrait de la pince"),
        ):
            if (out / path).is_file():
                images.append(
                    f'<figure><a href="{path}"><img loading="lazy" src="{path}" alt="{caption}"></a><figcaption>{caption}</figcaption></figure>'
                )
        links = " · ".join(
            f'<a href="{n}{suffix}">{name}</a>'
            for suffix, name in (
                (".json", "Verdict"),
                ("-actions.jsonl", "Commandes"),
                ("-trace.jsonl", "Trajectoires"),
                ("-hits.jsonl", "Incidents"),
            )
        )
        cards.append(
            f'<section id="m{n}"><h2>{label}</h2><p>{escape(r["prompt"])}</p><p>{links}</p><div>{"".join(images)}</div><a href="#top">Sommaire ↑</a></section>'
        )
    passed = sum(r["success"] is True for r in reports)
    version = escape(reports[0].get("protocol", "v3"))
    document = f"""<!doctype html><html lang="fr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RoboBench · Qualification {version}</title>
<style>
body{{margin:3rem auto;max-width:970px;padding:0 1rem;color:#102f40;font:16px/1.5 system-ui;background:#f7f9fa}}
a{{color:#06685f}}h1,h2{{letter-spacing:-.03em}}table{{border-collapse:collapse;display:block;overflow:auto}}
th,td{{padding:.5rem 1rem;border-bottom:1px solid #c9dade;text-align:right}}th:first-child{{text-align:left}}
section{{margin-top:3rem;border-top:solid 3px #06685f}}div{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(325px,100%),1fr));gap:1rem}}
figure{{margin:0}}img{{width:100%;border-radius:8px}}figcaption{{font-size:.875rem}}
</style><main id="top"><b>ROBOBENCH · {version.upper()} · RAPPORT PRIVÉ</b>
<h1>{passed} parcours réussis sur {len(reports)}</h1>
<p>MuJoCo {escape(reports[0]["engine_version"])} · UR10e · 2F-85 · Graine {reports[0]["seed"]}</p>
<p>Le contrôleur de référence utilise la vérité terrain. Aucun modèle évalué. Les vues de contrôle sont distinctes des observations demandées par le contrôleur. La durée réelle comprend le chargement et le rendu.</p>
<p><a href="summary.csv">CSV</a> · <a href="summary.json">JSON</a></p>
<table><tr><th>Mission</th><th>Verdict</th><th>Actions</th><th>Simulation (s)</th><th>Collisions</th><th>Durée réelle (s)</th></tr>
{"".join(rows)}</table>{"".join(cards)}</main></html>"""
    (out / "index.html").write_text(document, encoding="utf-8")
