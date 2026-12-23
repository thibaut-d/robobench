"""Three simultaneous cameras on the same recorded qpos sample. No simulation replay."""

import argparse
import json
import math
import os
from bisect import bisect_right
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from typing import Any

if __name__ == "__main__":
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from robobench.api import Data
from robobench.film_io import encoder, filters, jobs, render_stage, reserve, validate
from robobench.mj import Simulator
from robobench.scenes import V

from . import PROMPT, VERSION, scene
from .runtime import Cafe

type View = tuple[V, V, float]
W, H = 1920, 1080
FIRST, LAST = 100, 125
WIDE: View = ((-0.41, -2.17, 1.94), (0.0, 0.0, 0.72), 52.0)
REVERSE: View = ((0.37, 2.16, 1.90), (0.0, 0.0, 0.76), 52.0)
DINNER: View = ((-1.65, -1.47, 1.74), (-1.04, 0.0, 0.719), 44.0)
BUFFET: View = ((0.463, -0.965, 1.42), (1.069, 0.0, 0.806), 49.0)
PHOTO: View = ((-1.69, 0.0, 1.97), (-1.1, 0.0, 0.746), 37.5)
INK = "#10282c"
MINT = "#97e2cd"
GOLD = "#ffcf85"
WHITE = "#faf7ec"
NAMES = {
    "plate": "Assiette à dessert",
    "saucer": "Sous-tasse",
    "pastry": "Croissant",
    "spoon": "Petite cuillère",
    "cup": "Tasse",
    "sugar": "Sucrier",
    "pot": "Cafetière",
}
ACTIONS = {
    "start": "Approche du buffet",
    "approach": "Repérage sur le buffet",
    "pick": "Saisie sur le buffet",
    "carry": "Transport vers la table",
    "place": "Approche de la table",
    "release": "Dépose sur la table",
    "return": "Retour au buffet",
}


def close_up(p: V, source: bool) -> View:
    x, y, z = p
    if source and x > 1.2 and y > 0.30:
        return ((1.63, 0.18, 1.112), (x, y, 0.804), 34.0)
    if source and x > 1.0 and y > 0.30:
        return ((0.943, 0.831, 1.095), (x, y, 0.804), 34.0)
    sign = 1 if y >= 0 else -1
    return ((x + (0.30 if source else -0.32), y + 0.36 * sign, z + 0.338), (x, y, z + 0.064), 33.0)


def camera(s: Data, i: int) -> View:
    key = s["item"]
    piece = scene.ITEMS[key]
    source: V = s["source"]
    phase = s["action"]
    if phase == "start":
        return WIDE
    if phase == "approach":
        return BUFFET if source[1] > 0 else ((0.42, 1.09, 1.51), (1.03, -0.12, 0.789), 47.0)
    if phase == "pick":
        return close_up(source, True)
    if phase == "carry":
        return REVERSE if source[1] < 0 else WIDE
    if phase == "place":
        return ((-1.865, 0.16, 1.56), (-1.015, 0.0, 0.807), 54.0)
    if phase == "release":
        return close_up(piece.target, False)
    if key == "pot":
        return DINNER
    return WIDE if source[1] < 0 else REVERSE


@lru_cache(None)
def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    name = (
        ("segoeuib" if bold else "segoeui")
        if os.name == "nt"
        else ("DejaVuSans-Bold" if bold else "DejaVuSans")
    )
    return ImageFont.truetype(name + ".ttf", size)


def text(
    dr: ImageDraw.ImageDraw,
    x: int,
    y: int,
    s: str,
    sz: int,
    color: str = WHITE,
    bold: bool = True,
    anchor: str = "lm",
) -> None:
    dr.text((x, y), s, font=font(sz, bold), fill=color, anchor=anchor)


@lru_cache(2)
def badge(title: str, no: str) -> np.ndarray:
    im = Image.new("RGB", (640, 60), INK)
    dr = ImageDraw.Draw(im)
    text(dr, 24, 30, no, 20, MINT)
    text(dr, 73, 30, title, 25)
    return np.asarray(im)[::-1]


def caption(stage: Data, index: int, i: int, speed: int, last: bool = False) -> np.ndarray:
    im = Image.new("RGB", (1280, 120), INK)
    dr = ImageDraw.Draw(im)
    key = stage["item"]
    item = NAMES[scene.ITEMS[key].kind]
    if key[-1].isdigit():
        item += "  ·  Place " + key[-1]
    description = ACTIONS[stage["action"]]
    if key == "pot" and stage["action"] == "return":
        description = "Repli du bras"
    if last:
        description = "Service terminé"
        item = "Deux places dressées"
    text(dr, 28, 30, "ROBOBENCH     /     CAFÉ POUR DEUX", 17, MINT)
    text(dr, 26, 74, "Contrôleur de référence", 26)
    dr.line((358, 20, 358, 94), fill="#436266", width=2)
    text(dr, 389, 29, f"{index:02} / 12    {description}", 20, GOLD)
    text(dr, 388, 73, item, 32)
    text(dr, 1126, 31, "TEMPS SIMULÉ", 16, MINT, anchor="rm")
    text(dr, 1126, 73, f"{i // 6000:02}:{i // 100 % 60:02}", 31, anchor="rm")
    dr.rounded_rectangle((1154, 29, 1254, 88), radius=10, fill="#21474a")
    text(dr, 1204, 58, "FIN" if last else f"×{speed}", 24, MINT, anchor="mm")
    for j in range(12):
        dr.rectangle(
            (j * 107, 114, j * 107 + 102, 119),
            fill=MINT if j < index - 1 or last else GOLD if j == index - 1 else "#345357",
        )
    return np.asarray(im)[::-1]


class Studio:
    def __init__(self, r: Simulator):
        self.r = r
        r.m.vis.global_.offwidth = W
        r.m.vis.global_.offheight = H
        # The crop rows alone can exceed the old fixed scene capacity.
        capacity = max(3000, r.m.ngeom + r.m.nsite + 512)
        self.renderer = mj.Renderer(r.m, height=H, width=W, max_geom=capacity)
        try:
            self.renderer._gl_context.make_current()
            self.cam = mj.MjvCamera()
            mj.mjv_defaultCamera(self.cam)
        except BaseException:
            self.close()
            raise

    def close(self) -> None:
        self.renderer.close()

    def pose(self, q: np.ndarray, i: int) -> None:
        self.pose_at(q[i], i)

    def pose_at(self, row: np.ndarray, i: int) -> None:
        self.r.d.qpos[:] = row
        self.r.d.time = 0.5 + i / 100
        mj.mj_fwdPosition(self.r.m, self.r.d)

    def draw(self, v: View | str, rect: Any) -> None:
        if isinstance(v, str):
            cam = v
        else:
            eye, target, fov = v
            vec = np.asarray(target) - eye
            cam = self.cam
            cam.distance = float(np.linalg.norm(vec))
            cam.lookat[:] = target
            cam.azimuth = math.degrees(math.atan2(vec[1], vec[0]))
            cam.elevation = math.degrees(math.asin(vec[2] / cam.distance))
            self.r.m.vis.global_.fovy = fov
        self.renderer.update_scene(self.r.d, camera=cam, scene_option=self.r.sensors.options)
        mj.mjr_render(rect, self.renderer.scene, self.renderer._mjr_context)

    def read(self, w: int, h: int, img: np.ndarray | None = None) -> np.ndarray:
        if img is None:
            img = np.empty((h, w, 3), dtype=np.uint8)
        elif img.shape != (h, w, 3) or img.dtype != np.uint8 or not img.flags.c_contiguous:
            raise ValueError("Tampon RGB incompatible")
        mj.mjr_readPixels(img, None, mj.MjrRect(0, 0, w, h), self.renderer._mjr_context)
        return img

    def photo(self, view: View, w: int = 1280, h: int = 960) -> Image.Image:
        self.draw(view, mj.MjrRect(0, 0, w, h))
        return Image.fromarray(self.read(w, h)[::-1])

    def three(self, view: View, bar: np.ndarray, out: np.ndarray | None = None) -> np.ndarray:
        """Return an independent image unless the caller supplies a reusable buffer."""
        self.draw(view, mj.MjrRect(0, 120, 1280, 960))
        self.draw("mast", mj.MjrRect(1280, 540, 640, 480))
        self.draw("wrist", mj.MjrRect(1280, 0, 640, 480))
        buf = self.read(W, H, out)
        buf[:120, :1280] = bar
        buf[1020:, 1280:] = badge("Caméra du mât", "01")
        buf[480:540, 1280:] = badge("Caméra du poignet", "02")
        return buf


def sequence(trace: Data) -> list[Data]:
    shots = []
    for stage in trace["stages"]:
        row = stage.copy()
        row["source"] = trace["initial"][row["item"]]
        if row["action"] == "release":
            row["frame"] -= 180
        shots.append(row)
    if any(a["frame"] >= b["frame"] for a, b in zip(shots, shots[1:], strict=False)):
        raise ValueError("Chapitres hors séquence")
    return shots


def preview(studio: Studio, q: np.ndarray, shots: list[Data], out: Path) -> None:
    tiles = Image.new("RGB", (5 * 240, 12 * 180))
    j = 0
    for s, nxt in zip(shots, shots[1:], strict=False):
        if s["action"] in ("start", "return"):
            continue
        i = (s["frame"] + nxt["frame"]) // 2
        if s["action"] == "release":
            i = s["frame"] + 220
        studio.pose(q, i)
        tiles.paste(studio.photo(camera(s, i), 240, 180), ((j % 5) * 240, (j // 5) * 180))
        j += 1
    tiles.save(out / "shots.jpg", quality=94)
    studio.pose(q, len(q) - 1)
    studio.photo((PHOTO[0], (-1.088, 0.0, 0.74), 26.0), 1080, 528).save(out / "reference.png")
    studio.photo(DINNER).save(out / "dining.png")
    a = studio.three(PHOTO, caption(shots[-1], 12, len(q) - 1, 1, True))
    Image.fromarray(a[::-1]).resize((960, 540)).save(out / "end.png")


def encode(studio: Studio, q: np.ndarray, shots: list[Data], out: Path, video: Path) -> None:
    video.parent.mkdir(parents=True, exist_ok=True)
    if video.exists():
        raise FileExistsError(video)
    with render_stage(video.parent) as temp:
        tmp = temp / "render.mp4"
        desc = _write(studio, q, shots, tmp)
        (out / "video.json").write_text(json.dumps(desc, indent=2))
        tmp.rename(video)
        print(video)


def _write(studio: Studio, q: np.ndarray, shots: list[Data], tmp: Path) -> Data:
    starts = [s["frame"] for s in shots]
    chapters = []
    ids = list(scene.ITEMS)
    frames = 0
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-s",
        "1920x1080",
        "-pix_fmt",
        "rgb24",
        "-framerate",
        "25",
        "-i",
        "-",
        "-vf",
        filters(FIRST, LAST),
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-an",
        "-vcodec",
        "libx264",
        "-preset",
        "veryfast",
        "-threads",
        "4",
        "-crf",
        "16",
        "-g",
        "50",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(tmp),
    ]
    with encoder(cmd) as pipe:

        def send(a: np.ndarray, n: int = 1) -> None:
            nonlocal frames
            data = memoryview(a).cast("B")
            if pipe.write(data) != a.nbytes:
                raise OSError("Trame incomplète")
            frames += n

        studio.pose(q, 0)
        buf = studio.three(WIDE, caption(shots[0], 1, 0, 3))
        card = Image.new("RGB", (1216, 132), INK)
        dr = ImageDraw.Draw(card)
        text(dr, 26, 34, "CONSIGNE   /   MODÈLE PHOTO", 18, MINT)
        text(dr, 26, 85, PROMPT, 30)
        buf[152:284, 32:1248] = np.asarray(card)[::-1]
        send(buf, FIRST)
        prev = -1
        for i in range(0, len(q) - 1, 12):
            idx = bisect_right(starts, i) - 1
            s = shots[idx]
            if prev != idx:
                if s["action"] == "pick":
                    print(s["item"], i, flush=True)
                chapters.append(
                    dict(video_s=frames / 25, sim_s=i / 100, item=s["item"], phase=s["action"])
                )
                prev = idx
            studio.pose(q, i)
            send(studio.three(camera(s, i), caption(s, 1 + ids.index(s["item"]), i, 3), buf))
        studio.pose(q, len(q) - 1)
        send(studio.three(PHOTO, caption(shots[-1], 12, len(q) - 1, 3, True), buf), LAST)
    return dict(**validate(tmp, frames), chapters=chapters)


def render(out: Path, video: Path | None) -> None:
    with reserve("scene-22"), reserve("render", jobs()):
        if video and video.exists():
            raise FileExistsError(video)
        _render(out, video)


def _render(out: Path, video: Path | None) -> None:
    trace = json.loads((out / "trace.json").read_bytes())
    result = json.loads((out / "result.json").read_bytes())
    if not result["success"] or trace["protocol"] != VERSION:
        raise ValueError("Référence non validée")
    q = np.load(out / "poses.npy", mmap_mode="r")
    with closing(Cafe(trace["seed"])) as rig, closing(Studio(rig)) as studio:
        shots = sequence(trace)
        preview(studio, q, shots, out)
        if video:
            encode(studio, q, shots, out, video)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--video", type=Path)
    args = parser.parse_args()
    render(args.out, args.video)
