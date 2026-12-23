"""Private v4 reference films. Three optical views, one recorded physical state."""

from __future__ import annotations

import argparse
import json
from bisect import bisect_right
from contextlib import closing
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from robobench.cafe.film import GOLD, INK, MINT, Studio, View, text
from robobench.film_io import encoder, jobs, render_stage, reserve, validate
from robobench.reviewfilm import FIRST, LAST, _command, _digest
from robobench.v43.catalog import details
from robobench.v43.cells import Rig

from .catalog import TITLES as TITLE

GOAL = {
    20: "Combler les quatre manques dans le rang",
    21: "Produire trois axes courts",
    25: "Préparer deux colis · priorité au carton A",
    26: "Livrer le rayon frais en premier",
    28: "Assembler et contrôler deux séries",
}
END = {
    20: "Quatre salades repiquées",
    21: "Trois cycles · quatre axes rangés",
    25: "Sept articles emballés · une crème manquante",
    26: "Quatre colis frais déchargés",
    28: "Cinq galets conformes · un refus isolé",
}


def view(r: Rig, caption: str, i: int, last: int) -> View:
    n = r.number
    x, y, z = r.d.site_xpos[r.arm.site]
    wide = ((-0.57, -1.32, 1.98), (0.42, 0, 0.78), 56.0)
    opening = i < 230
    if n == 20:
        if opening:
            return ((1.49, -1.78, 1.72), (0.39, 0, 0.45), 48.0)
        if last - i < 266:
            return ((1.09, 0.12, 1.31), (0.84, 0.094, 0.1), 47.0)
        if z > 0.77:
            return ((1.77, -1.035, 1.235), (0.575, -0.07, 0.6), 56.0)
        if "cagette" in caption:
            return ((1.109, -0.896, 0.951), (0.601, -0.456, 0.58), 42.0)
        return ((1.52, -0.356, 0.785), (0.85, 0.09, 0.26), 49.0)
    if n == 21:
        if opening:
            return wide
        if last - i < 275 or "plateau" in caption:
            return ((0.251, -0.934, 1.39), (0.592, -0.343, 0.815), 42.0)
        if "ébauche" in caption:
            return ((0.365, 0.84, 1.35), (0.7, 0.36, 0.835), 39.0)
        if "porte" in caption or "Cycle" in caption:
            return ((0.044, -0.452, 1.342), (0.87, 0.0, 0.914), 50.0)
        return ((0.42, 0.206, 1.093), (0.881, 0, 0.89), 37.0)
    if n == 25:
        if last - i < 280:
            return ((-0.662, 0.06, 1.852), (-1.04, 0, 0.823), 47.0)
        if opening or abs(r.d.xpos[r.base, 0]) < 0.185:
            return ((-0.24, -2.36, 2.1), (0.0, 0.0, 0.78), 53.0)
        if "couché" in caption:
            return ((0.53, -0.075, 1.36), (0.988, -0.36, 0.812), 46.0)
        if r.d.xpos[r.base, 0] > 0.0:
            return ((0.395, -0.42, 1.245), (0.948, 0.012, 0.865), 63.0)
        return ((-1.566, -0.327, 1.501), (-1.038, 0, 0.846), 56.0)
    if n == 26:
        cx, cy, _ = r.d.body("roll").xpos
        if cx > 0.84 or (0.095 < cy < 1.53) or (cy > 1.5 and r.d.xpos[r.base, 1] < 1.46):
            return ((-1.16, -1.147, 2.962), (1.16, 0.842, 0.492), 49.0)
        if opening:
            return wide
        if cy > 1.5:
            return ((1.5, 0.987, 1.575), (0.73, 1.846, 0.80), 55.0)
        if 3530 < i < 7100:
            return ((1.24, 0.736, 1.49), (0.704, 0, 0.756), 56.0)
        return ((1.328, -0.789, 1.531), (0.676, 0, 0.77), 50.0)
    if n == 28 and hasattr(r.task, "REJECT"):
        if opening:
            return ((-0.18, 1.37, 1.97), (0.66, 0.14, 0.78), 48.0)
        if last - i < 260:
            return ((0.114, 1.16, 1.32), (0.706, 0.568, 0.784), 43.0)
        if y > 0.610:
            return ((0.194, 1.016, 1.137), (0.616, 0.745, 0.8), 38.0)
        if "Expédition" in caption and y > 0.16:
            return ((0.327, 1.095, 1.763), (0.735, 0.438, 0.803), 38.0)
        if "REBUT" in caption and y > 0.16:
            return ((0.107, 1.098, 1.64), (0.727, 0.407, 0.782), 47.0)
        if "REBUT" in caption:
            return ((0.942, 0.588, 1.183), (0.75, 0.162, 0.816), 42.0)
    if opening:
        return wide
    if last - i < 260:
        return ((1.02, 0.883, 1.55), (0.757, 0.338, 0.781), 43.0)
    if caption.startswith(("Emmanchement", "Contrôle", "Course insuffisante")) or (
        abs(y - 0.165) < 0.141 and z < 1.026
    ):
        return ((0.942, 0.588, 1.183), (0.75, 0.162, 0.816), 42.0)
    return ((1.06, 0.543, 1.828), (0.751, 0, 0.78), 57.0)


@lru_cache(maxsize=42)
def banner(n: int, caption: str, t: int, speed: int, end: bool, version: str = "v4") -> np.ndarray:
    im = Image.new("RGB", (1280, 120), INK)
    dr = ImageDraw.Draw(im)
    text(dr, 26, 30, f"ROBOBENCH   /   {n}     ·     {version.upper()}", 18, MINT)
    text(dr, 26, 76, TITLE[n], 25)
    text(dr, 425, 30, "RÉSULTAT" if end else "CONTRÔLEUR DE RÉFÉRENCE", 17, GOLD)
    text(dr, 425, 76, caption, min(23, 1100 // max(1, len(caption))))
    text(dr, 1134, 30, "SIMULATION", 16, MINT, anchor="rm")
    text(dr, 1134, 76, f"{t // 60:02}:{t % 60:02}", 26, anchor="rm")
    dr.rounded_rectangle((1155, 27, 1252, 87), radius=10, fill="#21474a")
    text(dr, 1203, 58, "FIN" if end else f"×{speed}", 22, MINT, anchor="mm")
    return np.asarray(im)[::-1]


def render(n: int, source: Path, dest: Path, check: bool, speed: int) -> None:
    path = source / f"{n}.json"
    npz = source / f"{n}.npz"
    meta = json.loads(path.read_bytes())
    task, config = details(n, meta["seed"], "mujoco", meta["protocol"])
    poses, metadata = _digest(npz), _digest(path)
    if (
        meta["controller"] != "reference"
        or meta["mission"] != n
        or meta["protocol"] not in ("v4", "v4.1", "v4.2", "v4.3")
        or meta["prompt"] != task.prompt
        or meta.get("poses_sha256", poses) != poses
        or not meta["success"]
        or meta["collisions"]
        or meta["scene_sha256"] != config["scene_sha256"]
        or (
            meta["protocol"] in ("v4.2", "v4.3")
            and meta.get("revision_sha256") != config["revision_sha256"]
        )
    ):
        raise ValueError("Trajectoire non qualifiée ou scène modifiée")
    dest.mkdir(parents=True, exist_ok=True)
    file = dest / f"{n}-reference.mp4"
    if not check and file.exists():
        raise FileExistsError(file)
    with (
        reserve(f"scene-{n}"),
        reserve("render", jobs()),
        closing(Rig(n, meta["seed"], version=meta["protocol"])) as r,
        closing(Studio(r)) as s,
        np.load(npz) as data,
    ):
        q = data["q"]
        lamps = data["lights"]
        last = len(q) - 1
        if (
            q.shape != (round(meta["sim_seconds"] * 100) + 1, r.m.nq)
            or not np.isfinite(q).all()
            or meta["frequency"] != 100
        ):
            raise ValueError("Trace incomplète")
        if meta["lamps"] != list(getattr(r.task, "LIGHTS", ())):
            raise ValueError("Liste de voyants incohérente")
        if meta["lamps"] and (
            lamps.shape != (len(q), len(meta["lamps"]), 4) or not np.isfinite(lamps).all()
        ):
            raise ValueError("Voyants incomplets")
        events = meta["events"]
        starts = [e[0] for e in events]

        def frame(i: int) -> np.ndarray:
            s.pose(q, i)
            for j, name in enumerate(meta["lamps"]):
                r.m.geom(name).rgba[:] = lamps[i, j]
            label = events[bisect_right(starts, i) - 1][1]
            desc = END[n] if i == last else GOAL[n] if not i or not label else label
            return s.three(
                view(r, label, i, last),
                banner(n, desc, i // 100, speed, i == last, meta["protocol"]),
            )

        if check:
            grid = Image.new("RGB", (1200, 900))
            for j, i in enumerate(np.linspace(0, last, 12, dtype=int)):
                grid.paste(
                    Image.fromarray(frame(int(i))[::-1]).resize((400, 225)),
                    (400 * (j % 3), 225 * (j // 3)),
                )
            grid.save(source / f"plan{n}.jpg", quality=92)
            return
        steps = range(0, last, 4 * speed)
        with render_stage(dest) as folder:
            temp = folder / "render.mp4"
            with encoder(_command(temp, False)) as proc:
                for j, i in enumerate([*steps, last]):
                    buf = memoryview(frame(i)).cast("B")
                    if proc.write(buf) != buf.nbytes:
                        raise OSError("Trame incomplète")
                    if j % 400 == 0:
                        print(n, i, last, flush=True)
            data_video = validate(temp, len(steps) - 1 + FIRST + LAST)
            if poses != _digest(npz) or metadata != _digest(path):
                raise ValueError("Sources modifiées en cours de rendu")
            stamp = dict(
                **data_video,
                speed=speed,
                scene=meta["scene_sha256"],
                poses=poses,
                metadata=metadata,
                video=_digest(temp),
            )
            temp.rename(file)
            (source / f"{n}-film.json").write_text(json.dumps(stamp, indent=2), encoding="utf-8")
            print(file, data_video, flush=True)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("mission", nargs="+", type=int, choices=list(TITLE))
    p.add_argument("--source", type=Path, default=Path("reports/v4"))
    p.add_argument("--dest", type=Path, default=Path("reports/v4/videos"))
    p.add_argument("--check", action="store_true")
    p.add_argument("--speed", type=int, choices=(1, 2, 3, 4), default=3)
    a = p.parse_args()
    for n in a.mission:
        render(n, a.source, a.dest, a.check, a.speed)


if __name__ == "__main__":
    main()
