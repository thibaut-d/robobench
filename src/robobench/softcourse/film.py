"""Private synchronized 720p replay of the three grip exercises."""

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
from robobench.softbench.film import PHASE, fmt, gauge
from robobench.v3.__main__ import dump

from .record import fingerprint
from .runtime import Rig
from .scene import ROWS, sources

TITLE = {31: "Transfert fragile", 32: "Classement par souplesse", 33: "Déballage électronique"}
INTRO = {
    31: "Compression limitée à 15 %",
    32: "Trois blocs à comparer",
    33: "Retirer les protections",
}


def angle(n: int, s: Data, slot: int) -> View:
    x, y = sources(n)[s["i"]]
    dest = ROWS[n][slot - 1]
    if n == 33 and s["t"] == 0:
        return ((1.24, -0.085, 1.56), (0.734, 0.0, 0.76), 43.0)
    if n == 33:
        if s["phase"] == "transfer" and s["i"] < 2:
            return ((x + 0.18, y - 0.22, 1.17), (x, y, 0.788), 32.0)
        if s["phase"] == "adjust":
            return ((x + 0.15, y - 0.31, 1.07), (x, y, 0.816), 34.0)
        if s["phase"] == "finish":
            return ((1.24, -0.085, 1.56), (0.734, 0.0, 0.76), 43.0)
    if s["t"] < 2.2 or s["phase"] in ("approach", "finish"):
        return ((1.63, -1.15, 1.98), (0.53, 0.0, 0.76), 48.0)
    if s["phase"] in ("probe", "adjust", "compare"):
        return ((x + 0.31, y - 0.038, 0.902), (x, y, 0.805), 36.0)
    if s["phase"] in ("release", "retreat", "lower"):
        return ((0.91, dest - 0.21, 1.17), (0.55, dest, 0.836), 39.0)
    return ((1.51, -0.47, 1.56), (0.696, 0.0, 0.86), 43.0)


def tray_measures(rows: list[Data]) -> None:
    """Track only pieces not yet grasped. Use all 100 Hz samples, including skipped frames."""
    origin = np.asarray(rows[0]["centres"])
    waiting = set(range(len(origin)))
    peak = 0.0
    compression = 0.0
    for row in rows:
        positions = np.asarray(row["centres"])
        for i in waiting:
            peak = max(peak, 1000 * float(np.linalg.norm(positions[i] - origin[i])))
        if row["target_n"] > 0:
            waiting.difference_update(row["bilateral"])
        compression = max(compression, 100 * max(row["compression"]))
        row.update(drift_mm=peak, peak_pct=compression)


def tray_bar(s: Data) -> np.ndarray:
    im = Image.new("RGB", (852, 80), INK)
    dr = ImageDraw.Draw(im)
    if s["t"] == 0:
        text(dr, 22, 22, "1    Retirer les deux mousses sans déplacer les cartes.", 21, "#64e5ff")
        text(
            dr,
            22,
            56,
            "2    Prendre les modules par les flancs et les déposer sur le vert.",
            21,
            MINT,
        )
    else:
        for x, label, value in [
            (18, "Effort par doigt", fmt(s["filtered_n"], 2) + " N"),
            (216, "Compression max.", fmt(s["peak_pct"]) + " %   /   20 %"),
            (498, "Déplacement max. avant prise", fmt(s["drift_mm"], 2) + " mm   /   5 mm"),
        ]:
            text(dr, x, 20, label, 18)
            text(dr, x, 52, value, 23, GOLD if x == 216 else MINT)
    return np.asarray(im)[::-1]


def tray_title(s: Data) -> str:
    if s["t"] == 0:
        return "33   /   Déballer deux modules électroniques"
    if s["phase"] == "finish":
        return "Deux modules déballés et deux protections récupérées."
    i = s["i"]
    if s["phase"] in ("lower", "retreat", "release"):
        return (
            "Récupérer la mousse sur le tapis bleu."
            if i < 2
            else "Poser le module sur le tapis vert, carte vers le haut."
        )
    if s["phase"] == "approach":
        return [
            "Les mousses protègent les puces pendant le transport.",
            "La deuxième protection est plus souple.",
            "Saisir le boîtier sans toucher le circuit imprimé.",
            "Éviter le connecteur blanc du dernier module.",
        ][i]
    if s["phase"] == "transfer" and i < 2:
        return "Les deux appuis maintenaient la mousse au-dessus des puces."
    return [
        "Serrer doucement pour ne pas écraser la mousse.",
        "À effort égal, cette mousse se comprime davantage.",
        "Les marques vertes indiquent où serrer le boîtier.",
        "La pince serre les flancs, à l’écart du connecteur.",
    ][i]


def banner(n: int, s: Data, sample: Data) -> np.ndarray:
    im = Image.new("RGB", (852, 54), INK)
    dr = ImageDraw.Draw(im)
    if n == 33:
        text(dr, 18, 27, tray_title(s), 22, MINT)
        text(dr, 834, 27, "Réf.    ×3", 18, GOLD, anchor="rm")
        return np.asarray(im)[::-1]
    text(dr, 18, 27, f"{n}   /   {TITLE[n]}", 20, MINT)
    i = s["i"]
    phase = s["phase"]
    if s["t"] < 2.2:
        msg = INTRO[n]
    elif phase == "finish":
        msg = "Dépose validée" if n == 31 else "Toutes les pièces sont en place"
    elif phase == "compare":
        msg = f"Bloc {i + 1}   ·   {fmt(sample['probe_width_mm'], 2)} mm à 1,25 N"
    elif n == 32 and phase in ("lift", "transfer", "lower", "release", "retreat"):
        msg = (
            f"Bloc {i + 1}   →   Case {sample['slot']}   ·   "
            + ["Souple", "Intermédiaire", "Ferme"][sample["slot"] - 1]
        )
    else:
        msg = PHASE[phase]
    text(dr, 711, 27, msg, 19, anchor="rm")
    text(dr, 834, 27, "Réf.    ×3", 18, GOLD, anchor="rm")
    return np.asarray(im)[::-1]


def summary(meta: Data) -> np.ndarray:
    n = meta["mission"]
    samples = meta["samples"]
    im = Image.new("RGB", (752, 240), INK)
    dr = ImageDraw.Draw(im)
    text(dr, 28, 36, f"{n}   /   {TITLE[n]}     ·     Mission réussie", 24, MINT)
    if n == 31:
        block = samples[0]
        lines = [
            f"Compression maximale    {fmt(block['peak_compression_pct'])} %   /   limite de 15 %",
            f"Levée    {fmt(block['lift_mm'] / 10)} cm      ·      Glissement vertical    {fmt(block['slip_mm'], 2)} mm",
            f"Écart à la cible    {fmt(block['error_mm'], 2)} mm      ·      Forme récupérée",
        ]
    elif n == 32:
        lines = [
            f"Case {s['slot']}     ·     Bloc {i + 1}     ·     {fmt(s['probe_width_mm'], 2)} mm à 1,25 N     ·     "
            + ["Souple", "Intermédiaire", "Ferme"][s["slot"] - 1]
            for i, s in sorted(enumerate(samples), key=lambda p: p[1]["slot"])
        ]
    else:
        drift = max(s["neighbour_drift_mm"] for s in samples)
        lines = [
            f"Compression des mousses    {fmt(samples[0]['peak_compression_pct'])} % et {fmt(samples[1]['peak_compression_pct'])} %   /   limite de 20 %",
            f"Déplacement maximal avant prise    {fmt(drift, 2)} mm   /   limite de 5 mm",
            f"Prises multiples    {meta['multiple_lifts']}      ·      Collisions interdites    {meta['collisions']}",
        ]
    for i, line in enumerate(lines):
        text(dr, 28, 94 + i * 50, line, 21, GOLD if i == 0 else MINT)
    return np.asarray(im)[::-1]


def render(folder: Path) -> Path:
    meta = read(folder / "course.json")
    poses, trace = folder / "course.npz", folder / "trace.jsonl"
    n, seed = meta["mission"], meta["seed"]
    expected = dict(
        success=True,
        controller="reference",
        engine="mujoco",
        frequency=100,
        scene_sha256=fingerprint(n, seed),
        poses_sha256=digest(poses),
        trace_sha256=digest(trace),
    )
    if not expected.items() <= meta.items():
        raise ValueError("Trace incompatible")
    rows = [json.loads(line) for line in trace.read_bytes().splitlines()]
    if n == 33:
        tray_measures(rows)
    out = folder / f"{n}-x3.mp4"
    if out.exists():
        raise FileExistsError(out)
    with (
        reserve("softbench"),
        reserve("render", jobs()),
        closing(Rig(n, seed)) as r,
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
            count = 0
            paused = set()
            revealed = False
            for i in frames:
                s.pose(q, i)
                row = rows[i]
                sample = meta["samples"][row["i"]]
                three(
                    s, angle(n, row, sample["slot"]), tray_bar(row) if n == 33 else gauge(row), buf
                )
                buf[666:, :852] = banner(n, row, sample)
                repeats = (131 if n == 33 else 31) if i == 0 else 1
                if (
                    n == 33
                    and row["phase"] == "adjust"
                    and rows[min(i + 12, len(rows) - 1)]["phase"] == "lift"
                    and row["bilateral"]
                    and row["i"] not in paused
                ):
                    repeats += 35
                    paused.add(row["i"])
                if n == 33 and not revealed and row["phase"] == "transfer":
                    repeats += 60
                    revealed = True
                count += repeats
                for _ in range(repeats):
                    pipe.write(buf.tobytes())
            buf[254:494, 50:802] = summary(meta)
            for _ in range(100):
                pipe.write(buf.tobytes())
        count += 100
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
