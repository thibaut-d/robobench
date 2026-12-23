"""Export an isolated GitHub Pages tree. Never upload files from here."""

import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Any

from .data import ACTIVE
from .media import REPORTS

PUBLIC = REPORTS / "pages-public"
SOURCE = Path(__file__).parent
REPO = "https://github.com/thibaut-d/robobench"


def export(local: Path, dest: Path, release: str | None = None) -> None:
    if release and not re.fullmatch(r"medias-[0-9-]+", release):
        raise ValueError("Identifiant de version de médias invalide")
    raw = (local / "data.js").read_text("utf8")
    data: dict[str, Any] = json.loads(raw.removeprefix("const DATA = ").strip().removesuffix(";"))
    expected = {f"ref43-{n}" if n <= 29 else f"ref5-{n}" for n in range(1, 35)}
    if (
        set(data["clips"]) - expected
        or any("robobench-" + s["version"] != ACTIVE for s in data["series"])
        or any(
            m.get("ref") != (f"ref43-{m['n']}" if m["n"] <= 29 else f"ref5-{m['n']}")
            for m in data["missions"]
            if m.get("ref") or release
        )
        or (
            release
            and (
                set(data["clips"]) != expected
                or [m["n"] for m in data["missions"]] != list(range(1, 35))
            )
        )
    ):
        raise ValueError("Catalogue incomplet ou obsolète, reconstruire le site local")
    assets: set[str] = set()
    if data["robot"]:
        assets.update(f"assets/robot-{i}.webp" for i in range(24))
    if data["coffee"]:
        assets.add("assets/coffee.png")
    if data.get("sensors"):
        assets.add("assets/mast.png")
    for clip in data["clips"].values():
        src = clip["src"]
        if not re.fullmatch(r"media/[a-z0-9-]+\.mp4", src):
            raise ValueError("Film hors catalogue")
        cover = "assets/" + Path(src).stem + ".jpg"
        if clip["cover"] != cover:
            raise ValueError("Vignette hors catalogue")
        assets.add(cover)
        clip.pop("sha")
        clip["src"] = f"{REPO}/releases/download/{release}/{Path(src).name}" if release else None
    content = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    if re.search(
        r"(?i)([a-z]:\\\\|/users/|\.env\b|(?:api_key|authorization|access_token|truth\.jsonl|source_sha256))",
        content,
    ):
        raise ValueError("Champ privé inattendu")
    (dest / "assets").mkdir(parents=True, exist_ok=True)
    for name in assets:
        path = local / name
        if not path.resolve().is_relative_to(local.resolve()):
            raise ValueError("Source hors du site local")
        shutil.copyfile(path, dest / name)
    html = (SOURCE / "index.html").read_text("utf8")
    html = html.replace(
        '<meta name="robots" content="noindex" />',
        f'<meta name="description" content="Explorez {len(data["missions"])} missions de robotique avec des vidéos de référence synchronisées en simulation." />',
    )
    if not release:
        html = html.replace('href="#videos">Vidéos', 'href="#videos">Galerie')
    html = html.replace("<b>RoboBench</b>", '<a href="credits.txt">RoboBench · Crédits</a>')
    (dest / "data.js").write_text("const DATA = " + content + ";\n", "utf8")
    (dest / ".nojekyll").touch()
    for name in ("app.js", "style.css"):
        shutil.copyfile(SOURCE / name, dest / name)
    for name in ("app.js", "style.css", "data.js"):
        stamp = hashlib.sha256((dest / name).read_bytes()).hexdigest()[:12]
        html = html.replace(f'"{name}"', f'"{name}?v={stamp}"')
    (dest / "index.html").write_text(html, "utf8")
    terms = ["RoboBench", Path("LICENSE").read_text("utf8")]
    revision = "c78175e250ba36b0c131b8886bdce64eb77bb22a"
    for robot in ("universal_robots_ur10e", "robotiq_2f85"):
        url = f"https://github.com/google-deepmind/mujoco_menagerie/tree/{revision}/{robot}"
        license_file = Path.home() / ".cache/robobench" / revision / robot / "LICENSE"
        terms.extend([robot, url, license_file.read_text("utf8")])
    (dest / "credits.txt").write_text("\n\n".join(terms), "utf8")
    allowed = assets | {"index.html", "credits.txt", "app.js", "data.js", "style.css", ".nojekyll"}
    for file in dest.rglob("*"):
        rel = file.relative_to(dest)
        if rel.parts[0] != ".git" and file.is_file() and rel.as_posix() not in allowed:
            raise ValueError(f"Fichier inattendu {rel}")
    print(f"{len(allowed)} fichiers · {len(data['clips'])} aperçus · {dest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release")
    export(REPORTS / "site-local", PUBLIC, parser.parse_args().release)
