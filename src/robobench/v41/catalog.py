"""Shared instructions for native and generic trials."""

import hashlib
from dataclasses import replace
from pathlib import Path

from robobench.science.missions import Mission
from robobench.v4 import catalog as v4

CONTACT = (
    " Prends les objets entre les patins, sans appuyer la paume ni les biellettes dessus. "
    "Les contacts de prise, les appuis prévus et la fermeture à vide sont permis. "
    "Un effleurement sans conséquence est journalisé. Évite les chocs, les poussées et les chutes. "
    "En cas d’arrêt de protection, observe, dégage doucement la pince puis corrige l’approche."
)
ORDER = (
    "Fabrique les galets demandés par le pupitre. Le grand voyant gauche indique la série à produire, turquoise A ou violette B. "
    "Relis-le après chaque dépose. Passe à la série urgente dès le changement de couleur, puis reprends la série interrompue. "
    "La commande est terminée quand ce voyant s’éteint. Le grand voyant droit indique le résultat du contrôle. "
    "À chaque changement, range le gabarit précédent et engage celui de la série demandée entre les butées de la presse. "
    "Pose un corps dans le berceau central, puis un roulement de même couleur de chaque côté, embouts vers le corps. "
    "Sur la rangée du haut, de gauche à droite, vérifie le gabarit, le roulement côté robot, "
    "le corps, le roulement côté pupitre puis la zone dégagée. Le vert confirme chaque condition. "
    "Retire la pince. Si le cycle ne démarre pas, vérifie les témoins et replace les éléments mal engagés sans forcer. "
    "Pendant le cycle (voyant de contrôle jaune), reste hors de la presse. Attends le retour des vérins. "
    "Saisis le galet assemblé par le corps. Au vert, dépose-le sur le râtelier de sa couleur. "
    "Au rouge, dépose le galet entier dans le bac rouge indépendant marqué « REBUT » et produis un remplacement si la série reste demandée."
)
SCENES = {f"v4-41-{n}": n for n in v4.MODULES}
CATALOG = {
    **v4.CATALOG,
    **{
        n: replace(
            v4.CATALOG[n], scene=scene, prompt=(ORDER if n == 28 else v4.PROMPTS[n]) + CONTACT
        )
        for scene, n in SCENES.items()
    },
}


def details(n: int, seed: int, engine: str, version: str) -> tuple[Mission, dict[str, str]]:
    if version != "v4.1":
        return v4.details(n, seed, engine, version)
    _, meta = v4.details(n, seed, engine, "v4")
    meta["protocol"] = version
    if n in v4.MODULES:
        h = hashlib.sha256(f"{version}/{CATALOG[n]}/{meta['scene_sha256']}".encode())
        for file in ("runtime.py", "contacts.py", *(("rollers.py",) if n == 28 else ())):
            h.update(
                file.encode()
                + b"\0"
                + Path(__file__).with_name(file).read_text(encoding="utf-8").encode()
            )
        meta["scene_sha256"] = h.hexdigest()
    return CATALOG[n], meta
