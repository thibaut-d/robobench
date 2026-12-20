"""Public tasks. Importing the catalogue never loads MuJoCo."""

import hashlib
from pathlib import Path

from robobench import protocol32
from robobench.science.missions import Mission

MODULES = {20: "lettuce", 21: "lathe", 25: "pharmacy", 26: "trolley", 28: "rollers"}
SCENES = {f"v4-{n}": n for n in MODULES}
PROMPTS = {
    20: "Complète la plantation de salades avec les plants de la cagette. Respecte le quinconce existant et préserve les plants déjà en place.",
    21: "Produis trois axes courts à partir des ébauches du bac. Range tous les axes terminés dans le plateau de sortie, y compris celui déjà dans le tour. Le cycle est automatique après insertion dans le mandrin et retrait du bras. Attends la réouverture et le feu vert avant de décharger. Laisse les ébauches longues dans le bac.",
    25: 'Prépare les cartons de parapharmacie, A en priorité. A demande un shampoing, une crème hydratante, un dentifrice et un sérum. B demande un shampoing, une crème hydratante, des pansements et un sérum. Garde les flacons debout dans les cartons, sans charge sur les sérums. Les emballages doivent pouvoir fermer. Signale les articles manquants de B par finish(answer={"missing":{"nom":quantité}}) en utilisant shampoing, crème, dentifrice, pansements ou sérum.',
    26: "Charge les dix colis des deux convoyeurs sur le chariot, avec les boissons lourdes en bas et sans poser de charge sur les fruits ni les œufs. Il doit desservir le frais, puis l’épicerie, puis les boissons. Dégage le bras pour le laisser partir. Rejoins le premier arrêt à gauche du quai. Au feu vert, dépose les quatre colis frais (fruits et œufs) sur le comptoir vert sans déplacer les autres.",
    28: "Fabrique trois galets turquoise A. Un ordre urgent de deux galets violets B arrivera en cours de production. Suis la couleur du voyant de priorité et reprends la série interrompue. Place le gabarit correspondant entre les vérins, puis le corps au centre et les deux roulements de même série aux extrémités, embouts vers le corps. La presse démarre quand la zone est dégagée. Après contrôle, dépose le galet complet sur sa couleur si le voyant de contrôle est vert. Isole tout refus sur la zone rouge et remplace-le.",
}
TITLES = {
    20: "Repiquage de salades",
    21: "Chargement du tour",
    25: "Parapharmacie",
    26: "Livraison en magasin",
    28: "Fabrication de galets",
}
BUDGETS = {20: 160, 21: 420, 25: 600, 26: 600, 28: 950}
CATALOG = {
    **protocol32.CATALOG,
    **{n: Mission(PROMPTS[n], s, BUDGETS[n], BUDGETS[n] * 6) for s, n in SCENES.items()},
}


def details(n: int, seed: int, engine: str, version: str) -> tuple[Mission, dict[str, str]]:
    if version != "v4":
        return protocol32.details(n, seed, engine, version)
    _, meta = protocol32.details(n, seed, engine, "v3.2")
    meta["protocol"] = "v4"
    if n in MODULES:
        root = Path(__file__).parent
        h = hashlib.sha256(f"v4/{n}/{seed}/{CATALOG[n]}/{meta['scene_sha256']}".encode())
        for path in (
            root / "runtime.py",
            root / (MODULES[n] + ".py"),
            root.parent / "v3" / "operations.py",
        ):
            h.update(path.name.encode() + b"\0" + path.read_text(encoding="utf-8").encode())
        meta["scene_sha256"] = h.hexdigest()
    return CATALOG[n], meta
