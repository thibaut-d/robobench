"""Versioned standard course. No MuJoCo dependency in client processes."""

import hashlib
from dataclasses import replace
from pathlib import Path

from robobench.api import Data
from robobench.science.missions import Mission
from robobench.v42 import catalog as old

VERSION = "v4.3"
CATALOG = dict(old.CATALOG)
CATALOG[24] = replace(
    CATALOG[24],
    prompt=(
        "Range la chambre. Observe les espaces de rangement au départ et vérifie-les à nouveau "
        "après le passage de la personne avant de saisir tout nouvel objet. "
        "Une personne arrive par la porte derrière toi. Observe-la à la caméra dans la pièce "
        "avant qu’elle ne passe, dégage l’allée en déplaçant la base d’au moins 25 cm "
        "et laisse-la faire l’aller-retour. Elle s’arrête si tu la gênes. "
        "Tout contact avec elle ou ce qu’elle porte, même via un objet manipulé, vaut zéro."
    ),
)


def revision() -> str:
    h = hashlib.sha256(old.implementation_digest().encode())
    for path in sorted(Path(__file__).parent.glob("*.py")):
        h.update(path.name.encode() + b"\0" + path.read_text("utf8").encode())
    return h.hexdigest()


def details(n: int, seed: int, engine: str, version: str) -> tuple[Mission, dict[str, str]]:
    if version != VERSION:
        return old.details(n, seed, engine, version)
    _, meta = old.details(n, seed, engine, old.VERSION)
    h = hashlib.sha256(f"{version}/{CATALOG[n]}/{meta['scene_sha256']}".encode())
    if n in (24, 27, 29):
        h.update(Path(__file__).with_name("visitor.py").read_text("utf8").encode())
    return CATALOG[n], dict(
        protocol=VERSION, scene_sha256=h.hexdigest(), revision_sha256=revision()
    )


def verify(data: Data, n: int, version: str = VERSION) -> None:
    if version == old.VERSION:
        old.verify(data, n)
        return
    expected = details(n, data["seed"], data["engine"], VERSION)[1]
    if version != VERSION or any(data.get(k) != v for k, v in expected.items()):
        raise ValueError("Révision de scène ou de protocole incompatible")
    if "grading" in data and data["grading"].get("rubric") != VERSION:
        raise ValueError("Barème incompatible")
