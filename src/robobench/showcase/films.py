"""Render complete 720p films from the v4.3 qualification traces, without re-simulation."""

import argparse
import json
import subprocess
from bisect import bisect_right
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from typing import Any

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw

from robobench.api import Data
from robobench.cafe import film as cafe
from robobench.cafe.film import GOLD, INK, MINT, Studio, View, font, text
from robobench.cafe.runtime import Cafe
from robobench.film_io import encoder, jobs, render_stage, reserve
from robobench.mj import Simulator
from robobench.review_frames import cam, final, goals, verb
from robobench.v4.film import END, GOAL, view
from robobench.v43 import cells, visitor
from robobench.v43.catalog import CATALOG, details

from .catalog import INTRO
from .media import FIRST, LAST, STRIDE, digest, read

SOURCE = Path("reports/ref43-web")
DEST = Path("reports/films43-web")
OBJECTIVES = {
    **GOAL,
    2: "Compter les objets rouges sur les tables",
    5: "Repérer le centre du cube rouge à 20 mm près",
    7: "Empiler les trois cubes et retirer la pince",
}


def ticks(last: int) -> list[int]:
    """100 Hz to 25 fps at 3x, including the final sample."""
    return [*range(0, last, STRIDE), last]


def model(n: int) -> Simulator:
    if n in GOAL:
        return cells.Rig(n, 42, version="v4.3")
    if n in (24, 27, 29):
        return visitor.Rig(n, 42)
    if n == 22:
        return Cafe(42)
    return Simulator(CATALOG[n].scene, 42, True)


def crossing(r: Simulator, i: int) -> tuple[View, str]:
    if 1280 <= i < 1920:
        return ((0.30, 1.39, 0.721), (-0.16, 2.069, 0.62), 46.0), "Dépôt de la boîte de thé"
    y = max(-1.28, min(1.13, float(r.d.body("visitor").xpos[1]) * 0.70))
    label = (
        "Arrivée du visiteur"
        if i < 616
        else "Le robot cède le passage"
        if i < 821
        else "Passage du visiteur"
        if i < 1280
        else "Retour du visiteur"
    )
    return ((-1.67, y + 0.458, 3.795), (-0.17, y, 0.72), 48.0), label


def shot(n: int, r: Any, i: int, last: int, e: Any) -> tuple[View, str]:
    if n in GOAL:
        return view(r, e[1], i, last), e[1] or GOAL[n]
    if n == 22:
        return cafe.camera(e, i) if last - i > 200 else cafe.PHOTO, cafe.ACTIONS[
            e["action"]
        ] + " · " + cafe.NAMES[cafe.scene.ITEMS[e["item"]].kind]
    if n == 24 and i < 3100:
        return crossing(r, i)
    return cam(23 if n == 24 else n, i / last, e, r, i), verb.get(e[2], goals[n])


def result(n: int, meta: Data) -> str:
    if n in END:
        return END[n]
    if n in (2, 5, 10, 22, 27):
        return {
            2: "Trois objets rouges",
            5: "Cube localisé",
            10: "Nouvelle position du cube retrouvée",
            22: "Deux places dressées",
            27: "Deux fruits récoltés",
        }[n]
    return final(n, meta)


@lru_cache(60)
def strip(
    n: int, label: str, t: int, end: bool, title: str = "", version: str = "v4.3"
) -> np.ndarray:
    im = Image.new("RGB", (852, 80), INK)
    dr = ImageDraw.Draw(im)
    title = title or INTRO.splitlines()[n - 1].split("|")[0]
    text(dr, 18, 19, f"ROBOBENCH   /   {n:02}     ·     {title}", 17, MINT)
    text(dr, 830, 19, f"RÉFÉRENCE   {version}     /     ×3", 16, GOLD, anchor="rm")
    size = 24
    while font(size).getlength(label) > 690:
        size -= 1
    text(dr, 18, 52, label, size)
    text(dr, 830, 52, "FIN" if end else f"{t // 60:02}:{t % 60:02}", 23, MINT, anchor="rm")
    return np.asarray(im)[::-1]


@lru_cache(2)
def side(label: str) -> np.ndarray:
    im = Image.new("RGB", (428, 39), INK)
    text(ImageDraw.Draw(im), 16, 19, label, 18)
    return np.asarray(im)[::-1]


def check(path: Path, count: int) -> None:
    info = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", str(path)]
        )
    )
    (stream,) = info["streams"]
    expected = dict(
        width=1280,
        height=720,
        codec_name="h264",
        pix_fmt="yuv420p",
        avg_frame_rate="25/1",
        nb_read_frames=str(count),
    )
    if not expected.items() <= stream.items() or float(stream["duration"]) != count / 25:
        raise ValueError(f"Flux incomplet {path}")


def command(path: Path) -> list[str]:
    cmd = (
        "ffmpeg -v error -f rawvideo -pix_fmt rgb24 -s 1280x720 -framerate 25 -i pipe:0 "
        "-vf vflip,scale=out_color_matrix=bt709 -an -c:v libx264 -threads 4 "
        "-preset veryfast -crf 20 -pix_fmt yuv420p -g 50 -colorspace bt709 -movflags +faststart"
    ).split()
    return [*cmd, str(path)]


def three(s: Studio, angle: View, bar: np.ndarray, buf: np.ndarray) -> bytes:
    s.draw(angle, mj.MjrRect(0, 80, 852, 640))
    s.draw("mast", mj.MjrRect(852, 360, 428, 321))
    s.draw("wrist", mj.MjrRect(852, 0, 428, 321))
    s.read(1280, 720, buf)
    buf[:80, :852] = bar
    buf[681:, 852:] = side("01    Caméra du mât")
    buf[321:360, 852:] = side("02    Caméra du poignet")
    return buf.tobytes()


def render(n: int) -> None:
    meta = read(SOURCE / f"{n}.json")
    poses = SOURCE / f"{n}.npz"
    mission, config = details(n, 42, "mujoco", "v4.3")
    expected = dict(
        mission=n,
        engine="mujoco",
        controller="reference",
        frequency=100,
        seed=42,
        success=True,
        collisions=0,
        prompt=mission.prompt,
        **config,
    )
    if not expected.items() <= meta.items():
        raise ValueError([k for k, v in expected.items() if meta.get(k) != v])
    sha = digest(poses)
    if meta.get("poses_sha256", sha) != sha:
        raise ValueError("Empreinte invalide")
    dest = DEST / f"{n}.mp4"
    receipt = dest.with_suffix(".json")
    base = dict(
        mission=n,
        **config,
        poses_sha256=sha,
        trace_sha256=digest(SOURCE / f"{n}.json"),
        speed=3,
        views=["exterior", "mast", "wrist"],
        seed=42,
    )
    if receipt.exists():
        prev = read(receipt)
        if all(prev.get(k) == v for k, v in base.items()) and digest(dest) == prev["sha256"]:
            return
        raise ValueError(f"Film existant incompatible {n}")
    DEST.mkdir(parents=True, exist_ok=True)
    with (
        reserve(f"scene-{n}"),
        reserve("render", jobs()),
        closing(model(n)) as r,
        np.load(poses) as data,
        render_stage(DEST) as stage,
    ):
        q = data["q"]
        last = len(q) - 1
        if q.shape != (round(meta["sim_seconds"] * 100) + 1, r.m.nq) or not np.isfinite(q).all():
            raise ValueError("Positions invalides")
        lamps = [r.m.geom(k).rgba for k in meta.get("lamps", [])]
        lights = data["lights"] if lamps else None
        if lights is not None and (
            lights.shape != (len(q), len(lamps), 4) or not np.isfinite(lights).all()
        ):
            raise ValueError("Voyants invalides")
        events: list[Any] = cafe.sequence(meta) if n == 22 else meta["events"]
        starts = [e["frame"] if n == 22 else e[0] for e in events]
        path = stage / "render.mp4"
        buf = np.empty((720, 1280, 3), dtype=np.uint8)
        r.m.vis.quality.offsamples = 0
        times = ticks(last)
        print("render", n, len(times), flush=True)
        with closing(Studio(r)) as s, encoder(command(path)) as pipe:
            for i in times:
                s.pose(q, i)
                if lights is not None:
                    for lamp, rgba in zip(lamps, lights[i], strict=True):
                        lamp[:] = rgba
                e = events[max(0, bisect_right(starts, i) - 1)]
                angle, label = shot(n, r, i, last, e)
                if n == 10 and i >= events[29][1]:
                    label = "Déplacement du cube sous l’effet d’une impulsion"
                if not i or n in (1, 2, 5):
                    label = OBJECTIVES.get(n, goals[n])
                if i == last:
                    label = result(n, meta)
                frame = three(s, angle, strip(n, label, i // 100, i == last), buf)
                for _ in range(1 + (FIRST if i == 0 else LAST if i == last else 0)):
                    pipe.write(frame)
        count = len(times) + FIRST + LAST
        check(path, count)
        record = dict(**base, frames=count, sim_ticks=last, sha256=digest(path))
        path.replace(dest)
        receipt.write_text(json.dumps(record, indent=2), encoding="utf8")
        print("ok", n, count, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("numbers", type=int, nargs="+")
    for number in parser.parse_args().numbers:
        render(number)
