"""Three-view storyboard for the local v3.2 reference gallery."""

from bisect import bisect_right
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

from .api import Data
from .cafe.film import GOLD, INK, MINT, H, Studio, View, W, text
from .mj import Simulator
from .review_poses import Rows
from .v3.catalog import CATALOG, MODULES
from .v3.runtime import Rig

titles = [
    "",
    "Mobilier de la pièce",
    "Objets rouges",
    "Inventaire des deux tables",
    "Approche d’une table",
    "Localisation du cube",
    "Prise et maintien",
    "Tour de trois cubes",
    "Transfert entre tables",
    "Tri par couleur",
    "Objet déplacé",
    "Entre deux parois",
    "Prise dans un angle",
    "Sous une tablette",
    "Contourner un montant",
    "Sous le meuble",
    "Objets fragiles",
    "Dépilage",
    "Lecture d’une étiquette",
    "Tri selon les étiquettes",
    "Espacement des plants",
    "Alimentation de machine",
    "Café pour deux",
    "Ranger la chambre",
    "Chambre habitée",
    "Deux commandes",
    "Palette de livraison",
    "Récolte sélective",
    "Atelier de petite série",
    "Puzzle vertical",
]
goals = [
    "",
    "Compter tables, chaises et étagères",
    "Compter les objets rouges à déplacer",
    "Visiter les deux tables et inventorier les objets",
    "S’arrêter à 50–80 cm du bord, face à la table",
    "Repérer le centre du cube à 3 cm près",
    "Soulever de 10 cm et stabiliser la prise",
    "Poser un cube sur l’autre sans les renverser",
    "Transporter le cube rouge sur la table opposée",
    "Répartir les trois cubes dans les bandes prévues",
    "Localiser le cube après une impulsion",
    "Passer la pince entre les parois",
    "Garder le voisin vert en place",
    "Sortir le cube sans toucher le plafond",
    "Contourner le poteau et replier le bras",
    "Passer par le côté du meuble",
    "Éviter les deux voisins verts",
    "Poser le bleu sur le gris, puis extraire le rouge",
    "Identifier le bon bac",
    "Ranger les trois cubes selon les inscriptions",
    "Former deux rangs en quinconce",
    "Poser deux axes, épaulement du bon côté",
    "Deux couverts et un service à partager",
    "Ranger les huit objets dans leurs bacs",
    "Ranger sans toucher la personne",
    "Préparer le carton prioritaire en premier",
    "Empiler dix colis et livrer le premier arrêt",
    "Récolter les fruits mûrs",
    "Livrer cinq supports et isoler le refus",
    "Reconstituer un carré stable de neuf pièces",
]
wide: View = ((0.12, -2.14, 1.98), (0.0, 0.0, 0.68), 55)
room: View = ((-1.63, -1.92, 2.25), (0.19, 0.0, 0.61), 53)
east: View = ((0.48, -1.06, 1.445), (1.552, 0.0, 0.77), 48)
west: View = ((-0.57, 0.96, 1.445), (-1.59, 0, 0.78), 46)
bench: View = ((1.39, -0.899, 1.485), (0.696, 0.0, 0.817), 43)
pan: View = ((1.42, -0.45, 1.99), (0.755, 0.0, 0.739), 44)
bwide: View = ((-0.598, -1.52, 1.55), (0.39, 0.0, 0.762), 53)
left: View = ((0.147, 0.91, 1.548), (0.715, 0.017, 0.813), 49)
bed: View = ((-2.54, 1.95, 2.50), (-0.10, 0.28, 0.66), 52)


def cam(n: int, frac: float, ev: list[Any], r: Simulator, i: int) -> View:
    name = ev[2]
    if n in (1, 2, 3, 4, 8, 9, 10):
        if frac < 0.12:
            return room
        if n in (1, 2, 3):
            return (
                east
                if frac < 0.35
                else room
                if frac < 0.59
                else west
                if frac < 0.88
                else ((2.42, -1.81, 2.10), (-0.18, 0, 0.78), 53)
            )
        if n == 4:
            return ((1.046, 1.73, 1.62), (0.689, 0.0, 0.62), 52)
        if n == 8:
            return (
                room
                if name.startswith(("move_b", "move_f", "rotate", "move_arm_to"))
                else east
                if frac < 0.55
                else west
            )
        if n == 10 and frac > 0.42:
            return ((0.97, 0.524, 1.236), (1.469, 0.009, 0.782), 42)
        return east
    if n in (5, 6, 7) or 11 <= n <= 19:
        if frac < 0.10:
            return bwide
        if frac > 0.86:
            return left if n >= 18 else pan
        if n == 11:
            return ((1.162, 0.159, 1.154), (0.555, 0.211, 0.852), 41) if frac < 0.52 else bench
        if n in (12, 13):
            return ((0.208, 0.12, 1.029), (0.656, -0.135, 0.865), 42) if frac < 0.55 else left
        if n == 15:
            return ((0.853, 0.733, 1.001), (0.765, -0.137, 0.914), 43) if frac < 0.62 else bench
        if n == 14:
            return ((0.946, -0.939, 1.481), (0.679, -0.025, 0.891), 48)
        if n in (18, 19):
            return left if frac < 0.28 else ((1.355, 0.038, 1.68), (0.733, 0.006, 0.764), 50)
        return (
            ((1.105, -0.574, 1.317), (0.628, -0.001, 0.805), 45)
            if n != 16
            else ((1.11, -0.303, 1.228), (0.614, -0.049, 0.795), 46)
        )
    if n in (23, 24):
        b = r.d.xpos[r.base]
        x, y = b[:2]
        if n == 24 and 1850 < i < 4850:
            if 2940 < i < 3600:
                return ((0.68, 1.28, 1.07), (-0.305, 2.1, 0.64), 52)
            return ((2.637, -0.937, 2.36), (-0.654, 0.14, 0.62), 62)
        if name.startswith(("move_b", "move_f", "rotate")) or frac < 0.025:
            return bed if y < 0.7 else ((2.198, -1.761, 2.107), (-0.805, 0.842, 0.702), 49)
        if x > 0.29 and y > 0.65:
            return ((0.43, 1.913, 1.482), (1.263, 0.937, 0.738), 58)
        if x > 0.26:
            return (
                ((0.935, -0.804, 0.259), (1.417, 0.209, 0.204), 46)
                if r.d.site_xpos[r.arm.site, 2] < 0.54
                else ((0.34, -1.59, 1.46), (1.04, 0.01, 0.867), 48)
            )
        if y > 1.5:
            return ((-1.25, 0.75, 1.676), (-2.127, 2.21, 0.615), 54)
        if x < -0.30:
            return ((-0.19, 1.89, 1.60), (-1.04, -0.05, 0.82), 45)
        if y > 1:
            return ((-0.984, 0.953, 1.266), (-0.107, 1.956, 0.697), 49)
        if y < -0.33:
            return ((-1.19, -0.805, 1.216), (0.081, -0.92, 0.687), 62)
        return bed
    if n == 25:
        if name.startswith(("move_f", "move_b", "rotate", "move_arm_to")) or frac < 0.04:
            return wide
        return (
            ((0.36, -0.798, 1.411), (0.95, 0.053, 0.91), 54)
            if r.d.xpos[r.base, 0] > 0
            else ((-0.34, -0.88, 1.52), (-1.04, 0, 0.795), 46)
        )
    if n == 29:
        if frac > 0.961:
            return ((0.682, -0.689, 0.584), (0.706, 0, 0.411), 47)
        return (
            ((1.277, -1.067, 1.04), (0.684, 0, 0.377), 52)
            if frac > 0.06
            else ((-0.63, -1.68, 1.48), (0.425, 0.0, 0.504), 54)
        )
    if frac < 0.06 or (0.46 < frac < 0.53):
        return bwide
    if n == 28:
        return (
            ((1.135, -0.336, 1.142), (0.755, 0.0, 0.825), 41)
            if name == "close_gripper" and abs(r.d.site_xpos[r.arm.site, 1]) < 0.1
            else ((1.061, 0.692, 1.762), (0.757, 0.0, 0.755), 52)
        )
    if n == 20:
        return (
            ((1.411, -0.472, 0.92), (0.731, 0.002, 0.185), 45)
            if frac < 0.83
            else ((1.074, 0.062, 1.44), (0.697, 0, 0.135), 40)
        )
    if n == 21:
        if frac > 0.92:
            return ((0.42, 0.011, 1.084), (0.862, 0.013, 0.803), 52)
        if frac > 0.51:
            return ((0.421, 0.387, 1.286), (0.76, 0.035, 0.804), 55)
        return ((0.231, 0.811, 1.383), (0.728, -0.016, 0.826), 42)
    if n == 26:
        return (
            ((1.39, 0.31, 1.58), (0.76, 0.205, 0.706), 47)
            if frac > 0.55
            else ((1.387, -0.433, 1.395), (0.754, 0.0, 0.791), 47)
        )
    return bench


verb = {
    "move_arm": "Positionnement de la pince",
    "move_arm_to_pose": "Repli du bras",
    "rotate": "Rotation de la base",
    "move_forward": "Avance de la base",
    "move_backward": "Marche arrière",
    "open_gripper": "Ouverture de la pince",
    "close_gripper": "Fermeture de la pince",
    "observe": "Observation",
    "get_robot_state": "Surveillance du cube",
}


def final(n: int, m: Data) -> str:
    a = m["verdict"].get("answer", {})
    if n == 1:
        return "2 tables, 2 chaises et 1 étagère"
    if n == 2:
        return f"{a['rouges']} objets rouges · cube, bouteille et tasse"
    if n == 3:
        return "3 cubes, 1 boîte, 1 bouteille et 1 tasse"
    if n in (5, 10):
        return "Centre en m    " + "   /   ".join(f"{v:.3f}".replace(".", ",") for v in a["xyz"])
    return {
        4: "Arrêt face à la table",
        6: "Cube maintenu au-dessus de la table",
        7: "Trois cubes en équilibre",
        8: "Transfert terminé",
        9: "Trois couleurs à leur place",
        17: "Les deux cubes sont séparés",
        18: "Cube rouge dans le bon bac",
        19: "Les trois cubes sont rangés",
        20: "Quatre godets en quinconce",
        21: "Deux axes en place, un restant dans le bac",
        23: "Huit objets rangés",
        24: "Huit objets rangés, personne évitée",
        25: "Les deux cartons sont prêts",
        26: "Cinq colis livrés, cinq restent sur la palette",
        28: "Cinq supports acceptés, un refus isolé",
        29: "Carré complet et stable",
    }.get(n, "Cube sur la cible jaune")


@lru_cache(maxsize=1)
def bar(n: int, action: str, ts: int, speed: int, end: bool) -> np.ndarray:
    im = Image.new("RGB", (1280, 120), INK)
    dr = ImageDraw.Draw(im)
    text(dr, 26, 30, f"ROBOBENCH   /   {n:02d}     ·     RÉFÉRENCE", 18, MINT)
    text(dr, 26, 76, titles[n], 26)
    text(
        dr,
        471,
        30,
        "OBJECTIF" if action == goals[n] else "RÉSULTAT" if end else "CONTRÔLEUR DE RÉFÉRENCE",
        18,
        GOLD,
    )
    text(dr, 471, 76, action, 23 if len(action) < 40 else 20)
    text(dr, 1132, 30, "SIMULATION", 16, MINT, anchor="rm")
    text(dr, 1132, 76, f"{ts // 60:02}:{ts % 60:02}", 28, anchor="rm")
    dr.rounded_rectangle((1155, 27, 1252, 87), radius=10, fill="#21474a")
    text(dr, 1203, 58, "FIN" if end else f"×{speed}", 22, MINT, anchor="mm")
    return np.asarray(im)[::-1]


type Frame = Callable[[int], np.ndarray]


@contextmanager
def frames(n: int, meta: Data, q: Rows, lights: Rows | None, speed: int) -> Iterator[Frame]:
    """Keep a single output buffer and release both GL and model on all exits."""
    events = meta["events"]
    starts = [event[0] for event in events]
    last = q.shape[0] - 1
    rig = Rig(n) if n in MODULES else Simulator(CATALOG[n].scene, 42, True)
    with closing(rig), closing(Studio(rig)) as studio:
        if q.shape[1] != rig.m.nq:
            raise ValueError(f"Pose incompatible avec la scène {n}")
        colors = [rig.m.geom(name).rgba[:3] for name in meta["labels"]]
        buf = np.empty((H, W, 3), dtype=np.uint8)

        def make(i: int) -> np.ndarray:
            studio.pose_at(q.read(i), i)
            sample = lights.read(i) if lights else None
            if sample is not None:
                for dest, rgb in zip(colors, sample, strict=True):
                    dest[:] = rgb
            ev = events[max(0, bisect_right(starts, i) - 1)]
            action = goals[n] if i == 0 or n in (1, 2, 5) else verb.get(ev[2], goals[n])
            if n == 10 and i >= events[29][1]:
                action = "Déplacement du cube sous l’effet d’une impulsion"
            if n == 28 and sample is not None and sample[0, 0] > 0.8:
                action = "Contrôle rouge · isoler le support"
            if n == 24 and 1850 < i < 4850:
                action = (
                    "Passage du visiteur"
                    if i <= 2940
                    else "Dépôt de la boîte de thé"
                    if i < 3600
                    else "Retour du visiteur"
                )
            if i == last:
                action = final(n, meta)
            view = cam(n, i / last, ev, rig, i)
            return studio.three(view, bar(n, action, i // 100, speed, i == last), buf)

        try:
            yield make
        finally:
            bar.cache_clear()


def plan(make: Frame, last: int, target: Path) -> None:
    sheet = Image.new("RGB", (960, 540))
    for j, fraction in enumerate((0, 0.27, 0.54, 0.73, 0.85, 1.0)):
        rgb = make(round(fraction * last))
        image = Image.frombytes("RGB", (W, H), memoryview(rgb), "raw", "RGB", 0, -1)
        sheet.paste(image.resize((320, 180)), (320 * (j % 3), 180 * (j // 3)))
    sheet.save(target, quality=90)
