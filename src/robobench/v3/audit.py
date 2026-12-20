"""Private operator probes, with no model, provider or access from MCP."""

import argparse
import base64
import json
from html import escape
from pathlib import Path

from robobench.api import Data, validate

from .catalog import MODULES, details
from .report import TITLES
from .runtime import Rig


class FirstApproach(Rig):
    """Interrupt the reference just before the first grasp. No pose injection."""

    def call(self, name: str, args: Data) -> Data:
        if name == "close_gripper":
            raise AtGrasp
        return super().call(name, args)


class AtGrasp(Exception):
    pass


def capture(out: Path, n: int, seed: int) -> Data:
    task, meta = details(n, seed, "mujoco", "v3")
    rig = FirstApproach(n, seed)
    record: Data = dict(**meta, mission=n, seed=seed, prompt=task.prompt, views=[])
    try:
        for stage in ("départ", "prise"):
            if stage == "prise":
                try:
                    rig.task.reference(rig)
                except AtGrasp:
                    pass
                else:
                    raise ValueError("Aucune commande de prise")
            elif rig.verdict()["success"]:
                raise ValueError("Victoire au départ")
            for camera in ("mast", "wrist"):
                image = rig.robot.observe(camera)
                if set(image) != {"image", "width", "height"}:
                    raise ValueError("Champs inattendus dans une observation")
                filename = f"{seed}-{n}-{len(record['views'])}-{camera}.png"
                (out / filename).write_bytes(base64.b64decode(image["image"], validate=True))
                record["views"].append(dict(stage=stage, camera=camera, file=filename))
        if rig.collisions or rig.verdict()["success"]:
            raise ValueError("Collision ou réussite avant la première prise")
        return record
    finally:
        rig.close()


def audit_log(folder: Path, n: int, seed: int) -> Data:
    task, meta = details(n, seed, "mujoco", "v3")
    report = json.loads((folder / f"{n}.json").read_text(encoding="utf-8"))
    if any(
        report[k] != v
        for k, v in dict(**meta, seed=seed, mission=n, controller="reference").items()
    ):
        raise ValueError("Révision de scène ou parcours incompatible")
    lines = (folder / f"{n}-actions.jsonl").read_text(encoding="utf-8").splitlines()
    if not 0 < len(lines) == report["actions"] <= task.max_actions:
        raise ValueError("Budget ou journal incomplet")
    previous = 0.0
    pauses = []
    for i, line in enumerate(lines, 1):
        a = json.loads(line)
        validate(a["name"], a["arguments"], "A")
        if (
            "error" in a
            or a["index"] != i
            or a["collisions"]
            or not previous <= a["start"] <= a["end"] <= report["sim_seconds"]
        ):
            raise ValueError(f"Commande incohérente à la ligne {i}")
        if a["start"] - previous > 0.001:
            pauses.append(dict(before=i, seconds=round(a["start"] - previous, 3)))
        previous = a["end"]
    hits = (folder / f"{n}-hits.jsonl").read_text(encoding="utf-8").splitlines()
    if hits or report["collisions"] or report["success"] is not True:
        raise ValueError("Parcours non validé")
    return dict(
        actions=len(lines),
        limit=task.max_actions,
        pauses=pauses,
        sim_seconds=report["sim_seconds"],
        collisions=report["collisions"],
    )


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--seed", type=int, nargs="+", choices=(42, 43), default=[42, 43])
    p.add_argument("--mission", type=int, nargs="+", choices=list(MODULES), default=list(MODULES))
    p.add_argument("--logs", help="Préfixe des dossiers de référence, suivi de la graine")
    args = p.parse_args()
    if len(set(args.seed)) != len(args.seed) or len(set(args.mission)) != len(args.mission):
        p.error("Graine ou mission répétée")
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    for seed in args.seed:
        for n in args.mission:
            row = capture(out, n, seed)
            if args.logs:
                row["log"] = audit_log(Path(f"{args.logs}{seed}"), n, seed)
            rows.append(row)
            (out / "audit.json").write_text(
                json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8"
            )
            print(seed, n, TITLES[n], flush=True)
    gallery(out, rows)


def gallery(out: Path, rows: list[Data]) -> None:
    html = """<!doctype html><meta charset="utf-8"><title>Audit des caméras · v3</title>
    <style>body{font:16px system-ui;max-width:1280px;margin:auto;background:#102732;color:white}
    img{width:100%}figure{display:inline-block;width:49%;margin:0 1% 1em 0}
    a{color:#7fe9ce}h2{border-top:1px solid #49828c;padding-top:1em}
    figcaption{padding:8px 0;color:#aed6de}nav{line-height:2}</style>
    <h1>Vues embarquées · v3</h1><p>Diagnostic privé, sans IA. La première approche utilise
    les positions privées du contrôleur. Cliquer pour ouvrir chaque vue en taille réelle.</p>"""
    for seed in sorted({r["seed"] for r in rows}):
        links = [
            f'<a href="#v{seed}-{r["mission"]}">{r["mission"]} · {TITLES[r["mission"]]}</a>'
            for r in rows
            if r["seed"] == seed
        ]
        html += f"<nav>Graine {seed} &nbsp; " + " &nbsp; ".join(links) + "</nav>"
    for row in rows:
        n = row["mission"]
        html += f"""<h2 id="v{row["seed"]}-{n}">{n} · {TITLES[n]} · graine {row["seed"]}</h2>
        <p>{escape(row["prompt"])}</p>"""
        if "log" in row:
            log = row["log"]
            html += f"""<p>Référence réussie · {log["actions"]} / {log["limit"]} actions ·
            {log["sim_seconds"]:.2f} s simulées · {log["collisions"]} collision interdite ·
            {len(log["pauses"])} attente(s) entre commandes</p>"""
        for v in row["views"]:
            camera = "Mât" if v["camera"] == "mast" else "Poignet"
            html += f"""<figure><figcaption>{camera} · {v["stage"]}</figcaption>
            <a href="{v["file"]}"><img loading="lazy" src="{v["file"]}"></a></figure>"""
        html += '<p><a href="#">Retour au sommaire</a></p>'
    (out / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()
