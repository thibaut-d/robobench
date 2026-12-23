"""Private synchronized 720p replay of the five force-controlled transfers."""

import argparse
import json
from contextlib import closing
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from robobench.api import Data
from robobench.cafe.film import GOLD, INK, MINT, Studio, View, text
from robobench.film_io import encoder, jobs, render_stage, reserve
from robobench.showcase.films import check, command, three, ticks
from robobench.showcase.media import digest, read
from robobench.v3.__main__ import dump

from .record import fingerprint
from .runtime import Rig
from .scene import COLORS, NAMES, YOUNG, Y

PHASE = {
    "init": "Cinq rigidités, une même masse",
    "approach": "Approche",
    "probe": "Test à 1,25 N",
    "adjust": "Réglage de la force",
    "lift": "Levée",
    "transfer": "Transfert",
    "lower": "Dépose",
    "release": "Relâchement",
    "retreat": "Retour à la forme initiale",
    "finish": "Cinq transferts réussis",
}


def fmt(v: float, d: int = 1) -> str:
    return f"{v:.{d}f}".replace(".", ",")


def angle(s: Data) -> View:
    i = s["i"]
    y = Y[i]
    if s["t"] < 2.2 or s["phase"] in ("approach", "finish"):
        return ((1.63, -1.15, 1.98), (0.53, 0.0, 0.76), 48.0)
    if s["phase"] in ("probe", "adjust"):
        return ((1.14, y - 0.026, 0.883), (0.82, y, 0.803), 35.0)
    if s["phase"] in ("release", "retreat"):
        return ((0.905, y - 0.056, 1.018), (0.548, y, 0.814), 40.0)
    return ((1.41, y - 0.43, 1.46), (0.696, y, 0.875), 37.0)


def gauge(s: Data) -> np.ndarray:
    im = Image.new("RGB", (852, 80), INK)
    dr = ImageDraw.Draw(im)
    values = [
        ("Consigne / doigt", fmt(s["target_n"], 2) + " N", s["target_n"] / 5, GOLD),
        ("Mesure / doigt", fmt(s["filtered_n"], 2) + " N", s["filtered_n"] / 5, MINT),
        ("Ouverture", fmt(s["width_mm"]) + " mm", s["width_mm"] / 86, MINT),
        (
            "Compression",
            fmt(max(0.0, 100 * s["compression"][s["i"]])) + " %",
            s["compression"][s["i"]] / 0.20,
            GOLD,
        ),
    ]
    for j, (label, val, v, c) in enumerate(values):
        x = j * 213 + 16
        text(dr, x, 16, label, 16)
        text(dr, x, 44, val, 25, c)
        dr.rectangle((x, 67, x + 178, 71), fill="#355057")
        if v > 0:
            dr.rectangle((x, 67, x + round(178 * min(v, 1)), 71), fill=c)
    return np.asarray(im)[::-1]


def banner(s: Data) -> np.ndarray:
    i = s["i"]
    im = Image.new("RGB", (852, 54), INK)
    dr = ImageDraw.Draw(im)
    if s["t"] < 2.2 or s["phase"] == "finish":
        text(dr, 18, 27, "ROBOBENCH   /   Banc de préhension", 20, MINT)
        msg = "5 blocs de 55 g" if s["t"] < 2.2 else PHASE["finish"]
    else:
        dr.rounded_rectangle(
            (18, 14, 43, 39), radius=5, fill=tuple(round(255 * x) for x in COLORS[i])
        )
        text(
            dr, 60, 27, f"{i + 1}/5   {NAMES[i].capitalize()}   ·   {fmt(YOUNG[i] / 1000)} kPa", 20
        )
        msg = PHASE[s["phase"]]
    text(dr, 691, 27, msg, 19, MINT, anchor="rm")
    text(dr, 834, 27, "Réf.    ×3", 18, GOLD, anchor="rm")
    return np.asarray(im)[::-1]


def summary(meta: Data) -> np.ndarray:
    im = Image.new("RGB", (785, 320), INK)
    dr = ImageDraw.Draw(im)
    text(dr, 22, 32, "Force moyenne par doigt en transport et compression maximale", 21, MINT)
    for x, label in zip(
        (22, 185, 334, 476, 611),
        ("Bloc", "Rigidité", "Consigne", "Mesure", "Compression"),
        strict=True,
    ):
        text(dr, x, 79, label, 18, GOLD)
    for i, rec in enumerate(meta["samples"]):
        y = 123 + 41 * i
        dr.rounded_rectangle(
            (22, y - 11, 44, y + 11), radius=4, fill=tuple(round(255 * x) for x in COLORS[i])
        )
        text(dr, 59, y, rec["name"].capitalize(), 20)
        for x, val in zip(
            (185, 334, 476, 611),
            (
                fmt(rec["young_pa"] / 1000) + " kPa",
                fmt(rec["target_n"], 2) + " N",
                fmt(rec["transfer_mean_n"], 2) + " N",
                fmt(rec["peak_compression_pct"]) + " %",
            ),
            strict=True,
        ):
            text(dr, x, y, val, 20)
    return np.asarray(im)[::-1]


def render(folder: Path) -> Path:
    meta = read(folder / "bench.json")
    poses, trace = folder / "bench.npz", folder / "trace.jsonl"
    expected = dict(
        success=True,
        controller="reference",
        engine="mujoco",
        frequency=100,
        scene_sha256=fingerprint(),
        poses_sha256=digest(poses),
        trace_sha256=digest(trace),
    )
    if not expected.items() <= meta.items():
        raise ValueError("Trace incompatible")
    rows = [json.loads(line) for line in trace.read_bytes().splitlines()]
    out = folder / "prehension-x3.mp4"
    if out.exists():
        raise FileExistsError(out)
    with (
        reserve("softbench"),
        reserve("render", jobs()),
        closing(Rig()) as r,
        np.load(poses) as data,
        render_stage(folder) as stage,
    ):
        q = data["q"]
        if (
            q.shape != (len(rows), r.m.nq)
            or len(q) != round(100 * meta["sim_seconds"]) + 1
            or not np.isfinite(q).all()
        ):
            raise ValueError("Trace incomplète")
        buf = np.empty((720, 1280, 3), dtype=np.uint8)
        frames = ticks(len(q) - 1)
        path = stage / "render.mp4"
        with closing(Studio(r)) as s, encoder(command(path)) as pipe:
            for i in frames:
                s.pose(q, i)
                row = rows[i]
                three(s, angle(row), gauge(row), buf)
                buf[666:, :852] = banner(row)
                for _ in range(31 if i == 0 else 1):
                    pipe.write(buf.tobytes())
            buf[214:534, 33:818] = summary(meta)
            for _ in range(100):
                pipe.write(buf.tobytes())
        count = len(frames) + 130
        check(path, count)
        receipt = dict(
            **expected,
            frames=count,
            speed=3,
            views=["exterior", "mast", "wrist"],
            sha256=digest(path),
        )
        path.replace(out)
        (folder / "film.json").write_text(dump(receipt), "utf8")
        return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    print(render(p.parse_args().folder).resolve())
