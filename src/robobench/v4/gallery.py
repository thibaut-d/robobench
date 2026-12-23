"""An offline screening room for verified reference exports, outside Git."""

import argparse
import json
from html import escape
from pathlib import Path

from robobench.reviewfilm import FIRST, _digest
from robobench.v43.catalog import details

from .catalog import TITLES

STYLE = """
*{box-sizing:border-box}body{margin:auto;max-width:1380px;background:#0a1a21;color:#f2f7f5;
font:16px/1.5 system-ui,sans-serif;padding:32px 4vw}a{color:#8ce5ce;text-underline-offset:4px}
h1,h2{margin:.25em 0;letter-spacing:-.03em}h1{font-size:clamp(28px,4vw,48px)}
header{margin-bottom:24px}b{color:#8ce5ce;letter-spacing:.13em;font-size:13px}
p{color:#c3d5da;margin:.6em 0}article{padding:24px 0 34px;border-top:1px solid #335259}
nav{display:flex;gap:12px;flex-wrap:wrap;margin:20px 0}nav a,button{background:#173840;
border:0;border-radius:6px;color:#dcf8ed;font:inherit;cursor:pointer;padding:7px 12px;text-decoration:none}
button{color:#f7d99c;font-size:14px;margin:6px 6px 0 0}button:hover,nav a:hover{background:#325967}
video{width:100%;border-radius:8px;display:block;background:#071116;aspect-ratio:16/9}
summary{cursor:pointer;color:#8ce5ce}small{color:#9fb8c0}section{display:grid;grid-template-columns: minmax(0,3fr) minmax(240px,1fr);gap:22px;margin-top:12px}
@media(max-width:900px){section{display:block}aside{margin-top:16px}body{padding:20px}}
"""
SCRIPT = """
for(const player of document.querySelectorAll('video')){
  player.onplay=()=>{ for(const other of document.querySelectorAll('video')) if(other!==player)other.pause() };
  for (const link of player.closest('article').querySelectorAll('button')){
    link.onclick=()=>{player.currentTime=Number(link.dataset.t);player.play()};
  }
}
"""


def write(dest: Path, sources: dict[int, Path]) -> None:
    version = ""
    cards = []
    links = []
    for n, folder in sorted(sources.items()):
        path = folder / f"{n}.json"
        meta = json.loads(path.read_bytes())
        if version and version != meta["protocol"]:
            raise ValueError("Versions différentes")
        version = meta["protocol"]
        stamp = json.loads((folder / f"{n}-film.json").read_bytes())
        movie = dest / f"{n}-reference.mp4"
        task, cfg = details(n, meta["seed"], "mujoco", meta["protocol"])
        if (
            stamp["metadata"] != _digest(path)
            or stamp["poses"] != _digest(folder / f"{n}.npz")
            or stamp["video"] != _digest(movie)
            or cfg["scene_sha256"] != stamp["scene"]
            or meta["scene_sha256"] != stamp["scene"]
            or (
                meta["protocol"] in ("v4.2", "v4.3")
                and meta.get("revision_sha256") != cfg["revision_sha256"]
            )
            or meta["controller"] != "reference"
            or meta["protocol"] not in ("v4", "v4.1", "v4.2", "v4.3")
            or meta["mission"] != n
            or meta["prompt"] != task.prompt
            or not meta["success"]
            or meta["collisions"]
        ):
            raise ValueError(f"Sources différentes pour la mission {n}")
        speed = int(stamp["speed"])
        buttons = []
        for frame, text in meta["events"]:
            if not text:
                continue
            seconds = (FIRST - 1) / 25 + frame / (100 * speed)
            label = f"{int(seconds) // 60:02}:{int(seconds) % 60:02}"
            buttons.append(f'<button data-t="{seconds:.2f}">{label} · {escape(text)}</button>')
        title = escape(TITLES[n])
        links.append(f'<a href="#m{n}">{n} · {title}</a>')
        cards.append(f"""<article id="m{n}"><b>MISSION {n} &nbsp; / &nbsp; RÉUSSITE</b>
<h2>{title}</h2><section><video preload="metadata" playsinline controls src="{movie.name}"></video>
<aside><b>CONSIGNE</b><p>{escape(task.prompt)}</p>
<p>{meta["actions"]} commandes · {meta["sim_seconds"]:.2f} s simulées<br>
{meta["collisions"]} collision interdite · graine {meta["seed"]}</p>
<a href="{movie.name}">Ouvrir le MP4 ×{speed}</a> &nbsp; <a href="#top">Sommaire ↑</a>
</aside></section><details><summary>Aller à un geste précis</summary>{"".join(buttons)}</details></article>""")
    html = f"""<!doctype html><html lang="fr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RoboBench · Séquences de référence {version}</title><style>{STYLE}</style>
<body id="top"><header><b>ROBOBENCH &nbsp; / &nbsp; {version.upper()} &nbsp; / &nbsp; MUJOCO</b>
<h1>Les gestes de référence</h1>
<p>Vue extérieure, mât et poignet synchronisés. Le contrôleur utilise les positions du simulateur.
Ces films vérifient la faisabilité physique des missions, sans modèle IA.</p>
<nav>{"".join(links)}</nav></header>{"".join(cards)}<script>{SCRIPT}</script></body></html>"""
    (dest / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, default=Path("reports/v4"))
    p.add_argument("--dest", type=Path, default=Path("reports/v4/videos"))
    p.add_argument("--mission", type=int, nargs="+", choices=list(TITLES), default=list(TITLES))
    args = p.parse_args()
    write(args.dest, {i: args.source for i in args.mission})
