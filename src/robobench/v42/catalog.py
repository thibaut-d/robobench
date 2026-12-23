"""Public tasks. Keep simulator imports on the worker side."""

import hashlib
from dataclasses import replace
from pathlib import Path

from robobench.api import Data
from robobench.science.missions import Mission
from robobench.v4.catalog import MODULES
from robobench.v41 import catalog as previous

from . import early

VERSION = "v4.2"
ARCHIVE = "robobench-v4.2"
EXTRA = {
    12: " Ne déplace pas le voisin de plus de 5 mm.",
    16: " Un déplacement supérieur à 5 mm d’un voisin est un dommage.",
    17: " Laisse le bleu relâché et stable sur le gris pendant 0,3 s avant de saisir le rouge.",
    21: " Maintiens la prise pendant l’insertion. Dégage tout le bras de la course de la porte. "
    "Attends le vert de la colonne lumineuse, même si la pièce porte déjà un repère vert.",
    22: " Transporte chaque élément du buffet en le soulevant de plus de 8 cm et en roulant "
    "plus de 30 cm avec lui en pince. Laisse les autres objets intacts et à leur place "
    "(tolérance 4 mm). Vise les positions de la photo à 18 mm près. Une fois la table prête, "
    "relâche tout et replie le bras en position stow.",
    24: " Observe la pièce au départ et vérifie les zones de rangement après le passage "
    "de la personne avant de saisir tout nouvel objet.",
    25: " La priorité porte sur la fin du remplissage. Termine A avant B.",
    27: " Dépose les fruits un à un au fond de la barquette sans les laisser tomber. Retire la pince et attends au moins une seconde.",
    29: " Les poses ratées sont comptées séparément des effondrements. "
    "Laisse le mur sans appui pendant au moins cinq secondes.",
}


def _prompt(n: int, prompt: str) -> str:
    if n <= 10:
        return early.prompt(n, prompt)
    if n == 26:
        prompt = prompt.replace(
            "Il doit desservir le frais, puis l’épicerie, puis les boissons.",
            "Ta mission couvre le chargement et la première livraison, celle du frais.",
        )
    if n == 28:
        prompt = prompt.replace(
            "Saisis le galet assemblé par le corps.",
            "Saisis le galet assemblé par le corps et soulève-le d’au moins 3 cm avant le transfert.",
        ).replace(
            "et produis un remplacement si la série reste demandée.",
            "puis suis le voyant de série pour le prochain kit.",
        )
    return prompt + EXTRA.get(n, "")


CATALOG = {n: replace(task, prompt=_prompt(n, task.prompt)) for n, task in previous.CATALOG.items()}


def revision() -> str:
    # Preserve the qualified v4.2 contract across the v4.3 dispatch refactor.
    # Any further source edit produces a fresh digest, never an old label.
    from robobench.compat42 import DISPATCH, QUALIFIED

    current = implementation_digest()
    return QUALIFIED if current == DISPATCH else current


def implementation_digest() -> str:
    """Include the worker and both action accounting paths in the measurement contract."""
    root = Path(__file__).parent
    files = sorted(root.glob("*.py")) + [
        root.parent / name
        for name in (
            "worker.py",
            "agent.py",
            "native.py",
            "benchmark.py",
            "science/missions.py",
            "science/challenges.py",
            "science/grading.py",
            "science/grading32.py",
            "v4/grading.py",
            "v41/grading.py",
        )
    ]
    h = hashlib.sha256()
    for path in files:
        h.update(
            path.relative_to(root.parent).as_posix().encode()
            + b"\0"
            + path.read_text(encoding="utf-8").encode()
        )
    return h.hexdigest()


def details(n: int, seed: int, engine: str, version: str) -> tuple[Mission, dict[str, str]]:
    if version != VERSION:
        return previous.details(n, seed, engine, version)
    _, meta = previous.details(n, seed, engine, "v4.1")
    task = CATALOG[n]
    h = hashlib.sha256(f"{VERSION}/{n}/{task}/{meta['scene_sha256']}".encode())
    if n in MODULES or n in (24, 27, 29):
        prefix = "cell" if n in MODULES else "advanced"
        for path in sorted(Path(__file__).parent.glob(prefix + "*.py")):
            h.update(path.name.encode() + b"\0" + path.read_text(encoding="utf-8").encode())
    return task, dict(protocol=VERSION, scene_sha256=h.hexdigest(), revision_sha256=revision())


def verify(data: Data, n: int) -> None:
    """Refuse cross-revision regrading, including records without provenance."""
    expected = details(n, data["seed"], data["engine"], VERSION)[1]
    if any(data.get(k) != v for k, v in expected.items()):
        raise ValueError("Révision de scène ou de protocole incompatible")
    if "grading" in data and data["grading"].get("rubric") != VERSION:
        raise ValueError("Barème incompatible")
