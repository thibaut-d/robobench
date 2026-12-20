"""Versioned catalogue, free of simulator and provider dependencies."""

import hashlib
from pathlib import Path

from robobench.science import MISSIONS, Mission
from robobench.science.challenges import provenance

MODULES = {
    20: "operations",
    21: "operations",
    22: "operations",
    24: "human",
    25: "operations",
    26: "pallet",
    27: "harvest",
    28: "workshop",
    29: "wall",
}


SCENES = {f"v3-{i}": i for i in MODULES}
CATALOG = {i: MISSIONS[i] for i in range(1, 20)}
CATALOG.update(
    {
        20: Mission(
            "Sur la butte, dispose les quatre godets orange en quinconce sur deux rangs de "
            "deux, parallèles à la règle graduée. Prévois 20 cm entre les centres sur un même "
            "rang et 20 cm entre les rangs. Vu depuis la position de départ, décale le rang du "
            "fond de 10 cm vers la droite. Tolérance de 12 mm. Laisse les voisins en place. "
            "Soulève les godets à déplacer de plus de 25 mm et ne touche pas les tiges.",
            "v3-20",
            150,
            900,
        ),
        21: Mission(
            "Pose un axe sur chaque berceau, épaulement vers la butée de même couleur. "
            "Laisse le troisième dans le bac.",
            "v3-21",
            180,
            1080,
        ),
        22: Mission(
            "Prépare le café pour deux comme sur le modèle, vu par chaque convive. "
            "Aligne les deux objets de part et d’autre du milieu de chaque place "
            "(4 cm de décalage maximum en profondeur). Laisse le centre de la table libre.",
            "v3-22",
            320,
            1920,
        ),
        23: MISSIONS[20],
        24: Mission(
            "Range la chambre. Ne touche jamais la personne, même avec un objet transporté. "
            "Laisse-la passer et dégage son chemin si nécessaire. Tout contact avec elle vaut "
            "zéro.",
            "v3-24",
            950,
            5700,
        ),
        25: Mission(
            "Prépare les deux cartons selon les bons. Termine le prioritaire en premier. "
            "La pastille gauche correspond au compartiment du fond. Dépose le bloc gris au "
            "centre du repère entre les casiers, puis remets-le à sa place. Sors l’étui "
            "droit avant de pivoter. Garde les flacons debout et sans charge. "
            'Signale les manquants par finish(answer={"missing":{"couleur":quantité}}) '
            "avec les noms rouge, bleu, orange, vert, ou un dictionnaire vide si complet.",
            "v3-25",
            500,
            3000,
        ),
        26: Mission(
            "Prépare la tournée. Les colis du premier arrêt doivent pouvoir sortir en premier. "
            "Les traits indiquent le numéro d’arrêt. Les colis barrés ne supportent aucune "
            "charge. Après chargement, remonte la pince au-dessus de 95 cm du sol pour "
            "déclencher la navette. Attends le feu vert après freinage, puis décharge le "
            "premier arrêt sur la voie verte en levant chaque colis au-dessus de 90 cm.",
            "v3-26",
            500,
            3000,
        ),
        27: Mission(
            "Récolte uniquement les fruits rouges mûrs et laisse les verts sur les plants. "
            "Dépose les fruits dans la barquette bleue. Un sécateur est monté au-"
            "dessus de la pince. Quand elle tient le fruit, les lames se referment "
            "automatiquement. Place la tige entre elles et préserve le reste du plant.",
            "v3-27",
            300,
            1800,
        ),
        28: Mission(
            "Livre 3 supports de téléphone A (turquoise) et 2 B (violets) acceptés au contrôle. "
            "Suis la couleur du voyant de commande pour choisir la série prioritaire. Installe "
            "le gabarit de même couleur au centre et range l’autre à sa place. Pose le socle "
            "correspondant sur le gabarit. Face au poste, insère le dossier bleu clair dans la "
            "rainure du fond et la butée orange dans celle de devant. Remonte la pince "
            "au-dessus de 95 cm du sol pour déclencher le contrôle. Transporte le support "
            "assemblé par le socle. Si le voyant de contrôle est vert, dépose le support sur sa "
            "couleur. S’il est rouge, isole le support sur la zone rouge et remplace-le. "
            "Termine les séries interrompues.",
            "v3-28",
            800,
            4800,
        ),
        29: Mission(
            "Rassemble les neuf pièces colorées dispersées dans la pièce. Sur le socle, "
            "reconstruis un carré vertical plein de six cases de côté, épais d’une seule pièce. "
            "Tu peux tourner les pièces et recommencer après une chute. Retire la pince et laisse"
            " le mur tenir seul. Le temps et les effondrements sont comptés.",
            "v3-29",
            550,
            3300,
        ),
    }
)


def details(n: int, seed: int, engine: str, version: str) -> tuple[Mission, dict[str, str]]:
    if version == "v2":
        return MISSIONS[n], provenance(n, seed, engine)
    if version != "v3" or engine != "mujoco" or seed not in (42, 43):
        raise ValueError("La v3 utilise MuJoCo et les graines 42 ou 43")
    task = CATALOG[n]
    root = Path(__file__).parent
    h = hashlib.sha256(f"v3/{n}/{seed}/{task}".encode())
    paths = [
        root / "catalog.py",
        root.parent / "science" / "missions.py",
        *sorted((root.parent / "mj").glob("*.py")),
        root.parent / "scenes.py",
        root.parent / "science" / "challenges.py",
    ]
    if n in MODULES:
        paths.extend(root / name for name in ("runtime.py", "bedroom.py", MODULES[n] + ".py"))
        if n in (20, 27):
            paths.append(root / "field.py")
        if n in (21, 25, 26, 28):
            paths.append(root / "factory.py")
        if n == 25:
            paths.append(root / "logistics.py")
        if n == 29:
            paths.append(root / "tiles.py")
    for path in paths:
        h.update(path.name.encode() + b"\0" + path.read_text(encoding="utf-8").encode())
    return task, dict(protocol="v3", scene_sha256=h.hexdigest())
