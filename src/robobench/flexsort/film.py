"""Private 720p replay of the sorting run, independent of the public inventory."""

import argparse
from bisect import bisect_right
from contextlib import closing
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from robobench.cafe.film import GOLD, INK, MINT, Studio, View, text
from robobench.film_io import encoder, jobs, render_stage, reserve
from robobench.showcase.films import check, command, strip, three, ticks
from robobench.showcase.media import FIRST, LAST, digest, read
from robobench.softbench.film import fmt
from robobench.sorting.film import angle, can_drop
from robobench.v3.__main__ import dump

from . import MISSION, VERSION
from .record import fingerprint
from .reference import SLOPES
from .runtime import Rig
from .scene import KEYS, SOFT


def slope_view(r: Rig, j: int) -> View:
    """Side views keep both ends and the load-bearing object visible."""
    x, y, z = map(float, r.d.body(KEYS[j]).xpos)
    if j == 22:
        return ((x + 0.398, y - 0.024, z + 0.201), (x, y + 0.025, z + 0.043), 36.0)
    if j == 25:
        return ((x - 0.09, y - 0.38, z + 0.185), (x - 0.014, y, z + 0.04), 36.0)
    return ((x + 0.20, y + 0.305, z + 0.175), (x - 0.02, y + 0.012, z + 0.04), 36.0)


def meters(values: np.ndarray, k: int) -> np.ndarray:
    im = Image.new("RGB", (852, 54), INK)
    dr = ImageDraw.Draw(im)
    target, measured, width = values[:3]
    for x, label, value in [
        (16, "Consigne", fmt(target, 2) + " N"),
        (210, "Mesure", fmt(measured, 2) + " N"),
        (405, "Pince", fmt(width) + " mm"),
        (586, "Compression", fmt(max(0, values[3 + k] * 100)) + " %"),
    ]:
        text(dr, x, 26, label, 17, MINT)
        text(dr, x + (126 if x == 586 else 90 if x < 405 else 63), 26, value, 20, GOLD)
    return np.asarray(im)[::-1]


def summary(measures: np.ndarray, meta: dict, probes: list[int]) -> np.ndarray:
    """Report each real measurement at the transition from probing to holding."""
    holding = [t for t, label in meta["events"] if label.startswith("Maintien")]
    im = Image.new("RGB", (754, 228), INK)
    dr = ImageDraw.Draw(im)
    text(dr, 24, 31, "Mousses PP    /    Effort par doigt et compression sous la pince", 21, MINT)
    for x, label in zip(
        (24, 165, 383, 529),
        ("Calage", "Ouverture à 1,25 N", "Maintien", "Compression max."),
        strict=True,
    ):
        text(dr, x, 77, label, 18, GOLD)
    for j, (start, t) in enumerate(zip(probes, holding, strict=True)):
        if t <= start or measures[t - 1, 0] != 1.25:
            raise ValueError("Palpation incohérente")
        y = 116 + 40 * j
        text(dr, 24, y, f"0{j + 1}", 20)
        text(dr, 165, y, fmt(measures[t - 1, 2], 2) + " mm", 20)
        text(dr, 383, y, fmt(measures[t, 0], 2) + " N", 20)
        text(dr, 529, y, fmt(meta["compression_pct"][j]) + " %", 20)
    return np.asarray(im)[::-1]


def render(folder: Path) -> Path:
    meta = read(folder / "34.json")
    poses = folder / "34.npz"
    expected = dict(
        mission=34,
        controller="reference",
        engine="mujoco",
        protocol=VERSION,
        success=True,
        prompt=MISSION.prompt,
        frequency=100,
        scene_sha256=fingerprint(meta["seed"]),
        poses_sha256=digest(poses),
    )
    if not expected.items() <= meta.items():
        raise ValueError("Enregistrement incomplet ou scène modifiée")
    out = folder / "34-tri-x3.mp4"
    if out.exists():
        raise FileExistsError(out)
    with (
        reserve("scene-34"),
        reserve("render", jobs()),
        closing(Rig()) as r,
        np.load(poses) as data,
        render_stage(folder) as stage,
    ):
        q = data["q"]
        measures = data["measurements"]
        if measures.shape != (len(q), 3 + len(SOFT)) or not np.isfinite(measures).all():
            raise ValueError("Mesures manquantes")
        last = len(q) - 1
        if q.shape != (round(meta["sim_seconds"] * 100) + 1, r.m.nq) or not np.isfinite(q).all():
            raise ValueError("Positions invalides")
        frames = ticks(last)
        starts, descriptions = zip(*meta["events"], strict=True)
        # The blue can starts across a carton. Its actual pose can change
        # before the arm arrives. Never imply that it stayed on its support.
        can_label = "Prise   ·   canette   ·   Dégager le dessus"
        pickup = starts[descriptions.index(can_label)]
        joint = int(r.m.body("piece12").jntadr[0])
        address = int(r.m.jnt_qposadr[joint])
        fall = can_drop(q[:, address + 2], pickup)
        r.m.vis.quality.offsamples = 0
        buf = np.empty((720, 1280, 3), dtype=np.uint8)
        path = stage / "render.mp4"
        probes = [t for t, desc in meta["events"] if desc.startswith("Sonder")]
        if len(probes) != len(SOFT):
            raise ValueError("Palpations manquantes")
        results = summary(measures, meta, probes)
        with closing(Studio(r)) as s, encoder(command(path)) as pipe:
            for i in frames:
                s.pose(q, i)
                caption = descriptions[bisect_right(starts, i) - 1]
                view = angle(r, caption, i, last)
                for j, clue in SLOPES.items():
                    if clue in caption:
                        view = slope_view(r, j)
                        evidence = meta["bearings"][KEYS[j]]["before_grip"]
                        caption = f"{clue}   ·   Incliner la pince de {fmt(evidence['angle_deg'])}°"
                        break
                if i < 155:
                    caption = "Trier les 33 objets sans mélanger les matières"
                elif caption.startswith("Prise"):
                    for clue, label in (
                        ("Goulot", "Saisir le bidon par son goulot décentré"),
                        ("dans le carton", "Extraire la capsule sans heurter le carton"),
                        ("Extraire", "Sortir le pot du second compartiment"),
                        ("cloison", "Soulever le carton vide par sa cloison"),
                        ("deux pots", "Retirer l’étui posé sur les deux pots"),
                        ("taille", "Serrer le flacon dans sa partie étroite"),
                        ("bord", "Aligner la pince sur l’étui près du bord"),
                    ):
                        if clue in caption:
                            caption = label
                            break
                if fall is not None:
                    if fall - 280 <= i < fall + 160:
                        caption = "La canette bleue roule du carton vers le bord du tapis"
                        y = float(q[fall, address + 1])
                        view = ((1.40, y - 0.17, 1.10), (0.941, y + 0.015, 0.813), 32.0)
                    elif descriptions[bisect_right(starts, i) - 1] == can_label:
                        caption = "Reprendre la canette à sa nouvelle position"
                        y = float(q[pickup, address + 1])
                        view = ((1.53, y - 0.35, 1.36), (0.959, y + 0.045, 0.868), 34.0)
                active = caption.startswith(("Sonder", "Maintien")) or (
                    "calage" in caption and measures[i, 0] > 0
                )
                k = bisect_right(probes, i) - 1
                if caption.startswith("Sonder"):
                    x, y, _ = r.vertices[k].mean(axis=(0, 1, 2))
                    view = ((x + 0.32, y - 0.095, 0.955), (x, y, 0.821), 38.0)
                elif caption.startswith("Maintien"):
                    x, y, z = r.vertices[k].mean(axis=(0, 1, 2))
                    view = ((x + 0.41, y - 0.15, z + 0.209), (x, y, z + 0.035), 38.0)
                if i == last:
                    caption = f"{meta['useful']} emballages triés   ·   {meta['control']} objets au contrôle"
                bar = strip(
                    34,
                    caption,
                    i // 100,
                    i == last,
                    "Tri sur tapis et effort de préhension",
                    VERSION,
                )
                payload = three(s, view, bar, buf)
                if active and k >= 0:
                    buf[666:, :852] = meters(measures[i], k)
                    payload = buf.tobytes()
                for _ in range(1 + (FIRST if i == 0 else LAST if i == last else 0)):
                    pipe.write(payload)
            buf[268:496, 49:803] = results
            for _ in range(100):
                pipe.write(buf.tobytes())
        count = len(frames) + FIRST + LAST + 100
        check(path, count)
        receipt = dict(
            **expected,
            frames=count,
            can_drop_seconds=None if fall is None else fall / 100,
            speed=3,
            views=["exterior", "mast", "wrist"],
            sha256=digest(path),
        )
        path.replace(out)
        (folder / "34-film.json").write_text(dump(receipt), encoding="utf8")
        return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    print(render(p.parse_args().folder).resolve())
