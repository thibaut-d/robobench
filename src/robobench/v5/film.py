"""Private 720p replay of the field run, independent of the public inventory."""

import argparse
from bisect import bisect_right
from contextlib import closing
from pathlib import Path

import numpy as np

from robobench.cafe.film import Studio, View
from robobench.film_io import encoder, jobs, render_stage, reserve
from robobench.showcase.films import check, command, strip, three, ticks
from robobench.showcase.media import FIRST, LAST, digest, read
from robobench.v3.__main__ import dump

from . import VERSION, WEEDING
from .record import fingerprint
from .runtime import Rig


def angle(r: Rig, caption: str, i: int, last: int) -> View:
    y = float(r.d.xpos[r.base, 1])
    u, v, z = map(float, r.d.site_xpos[r.arm.site])
    if last - i < 225:
        return ((1.15, y - 0.93, 1.52), (0.59, y - 0.4, 0.535), 36.0)
    if i < 225 or "allée" in caption or "Repli" in caption:
        return ((1.84, y - 1.83, 1.84), (0.49, y + 0.24, 0.53), 53.0)
    if "panier" in caption and v < y - 0.28:
        return ((1.38, y - 1.10, 1.39), (0.598, y - 0.40, 0.776), 46.0)
    if z < 0.67 and ("Approche" in caption or "extraction" in caption):
        rise = max(0.0, z - 0.19)
        return ((u + 0.41, v - 0.36, 0.51 + rise * 0.75), (u, v, 0.202 + rise * 0.81), 44.0)
    return ((1.70, y - 1.13, 1.39), (0.62, y - 0.09, 0.66), 54.0)


def render(folder: Path) -> Path:
    meta = read(folder / "30.json")
    poses = folder / "30.npz"
    expected = dict(
        mission=30,
        controller="reference",
        engine="mujoco",
        protocol=VERSION,
        success=True,
        prompt=WEEDING.prompt,
        frequency=100,
        scene_sha256=fingerprint(meta["seed"]),
        poses_sha256=digest(poses),
    )
    if not expected.items() <= meta.items():
        raise ValueError("Enregistrement incomplet ou scène modifiée")
    out = folder / "30-desherbage-x3.mp4"
    if out.exists():
        raise FileExistsError(out)
    with (
        reserve("scene-30"),
        reserve("render", jobs()),
        closing(Rig(meta["seed"])) as r,
        np.load(poses) as data,
        render_stage(folder) as stage,
    ):
        q = data["q"]
        last = len(q) - 1
        if q.shape != (round(meta["sim_seconds"] * 100) + 1, r.m.nq) or not np.isfinite(q).all():
            raise ValueError("Positions invalides")
        frames = ticks(last)
        starts, descriptions = zip(*meta["events"], strict=True)
        r.m.vis.quality.offsamples = 0
        buf = np.empty((720, 1280, 3), dtype=np.uint8)
        path = stage / "render.mp4"
        with closing(Studio(r)) as s, encoder(command(path)) as pipe:
            for i in frames:
                s.pose(q, i)
                caption = descriptions[bisect_right(starts, i) - 1]
                view = angle(r, caption, i, last)
                if i < 225:
                    caption = "Retirer les herbes à fleurs jaunes sans abîmer les laitues"
                if i == last:
                    caption = f"{len(meta['collected'])} herbes collectées   ·   {meta['damaged']} laitue abîmée"
                bar = strip(30, caption, i // 100, i == last, "Désherbage sélectif", VERSION)
                payload = three(s, view, bar, buf)
                for _ in range(1 + (FIRST if i == 0 else LAST if i == last else 0)):
                    pipe.write(payload)
        count = len(frames) + FIRST + LAST
        check(path, count)
        receipt = dict(
            **expected,
            frames=count,
            speed=3,
            views=["exterior", "mast", "wrist"],
            sha256=digest(path),
        )
        path.replace(out)
        (folder / "30-film.json").write_text(dump(receipt), encoding="utf8")
        return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    print(render(p.parse_args().folder).resolve())
