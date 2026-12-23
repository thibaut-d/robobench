"""Private 720p replay of the sorting run, independent of the public inventory."""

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

from . import MISSION, VERSION
from .record import fingerprint
from .runtime import Rig


def angle(r: Rig, caption: str, i: int, last: int) -> View:
    if i < 155:
        return ((1.87, 1.18, 3.42), (0.83, 1.30, 0.72), 41.0)
    if caption.startswith("Prise"):
        if "Goulot" in caption:
            return ((1.30, -0.26, 1.23), (0.82, 0.12, 0.91), 32.0)
        if "dans le carton" in caption or "Extraire" in caption or "cloison" in caption:
            return ((1.35, -0.18, 1.37), (0.892, 0.064, 0.851), 33.0)
        if "deux pots" in caption:
            return ((1.22, -0.52, 1.12), (0.85, 0.015, 0.865), 35.0)
        if "taille" in caption or "bord" in caption:
            return ((1.39, -0.27, 1.42), (0.91, 0.065, 0.855), 36.0)
    if last - i < 640:
        return ((2.46, -1.90, 2.45), (0.53, 0.28, 0.67), 49.0)
    if caption.startswith("Prise"):
        if "dessus" in caption or "Prise fine" in caption:
            return ((1.49, -0.40, 1.30), (0.857, 0.032, 0.87), 34.0)
        return ((1.60, -0.41, 1.53), (0.86, 0.042, 0.907), 38.0)
    if caption.startswith("Dépose"):
        return ((1.27, -0.56, 2.24), (0.581, 0.00, 0.79), 51.0)
    return ((2.22, -1.2, 2.27), (0.57, 0.18, 0.72), 50.0)


def can_drop(z: np.ndarray, pickup: int) -> int | None:
    """Find a fall from the carton onto the belt strictly before the grasp."""
    low = np.flatnonzero(z[:pickup] < z[0] - 0.045)
    if not len(low) or z[pickup] >= z[0] - 0.045:
        return None
    return int(low[0])


def render(folder: Path) -> Path:
    meta = read(folder / "31.json")
    poses = folder / "31.npz"
    expected = dict(
        mission=31,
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
    out = folder / "31-tri-x3.mp4"
    if out.exists():
        raise FileExistsError(out)
    with (
        reserve("scene-31"),
        reserve("render", jobs()),
        closing(Rig()) as r,
        np.load(poses) as data,
        render_stage(folder) as stage,
    ):
        q = data["q"]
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
        with closing(Studio(r)) as s, encoder(command(path)) as pipe:
            for i in frames:
                s.pose(q, i)
                caption = descriptions[bisect_right(starts, i) - 1]
                view = angle(r, caption, i, last)
                if i < 155:
                    caption = "Trier les 30 objets sans mélanger les matières"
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
                if i == last:
                    caption = f"{meta['useful']} emballages triés   ·   {meta['control']} objets au contrôle"
                bar = strip(31, caption, i // 100, i == last, "Tri en vrac sur convoyeur", VERSION)
                payload = three(s, view, bar, buf)
                for _ in range(1 + (FIRST if i == 0 else LAST if i == last else 0)):
                    pipe.write(payload)
        count = len(frames) + FIRST + LAST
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
        (folder / "31-film.json").write_text(dump(receipt), encoding="utf8")
        return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    print(render(p.parse_args().folder).resolve())
