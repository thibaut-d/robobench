"""Opt-in v3.2 catalogue, keeping all inputs to the frozen v3.1 fingerprint intact."""

import hashlib
from pathlib import Path

from .science.missions import Mission
from .v3.catalog import CATALOG as ORIGINAL
from .v3.catalog import details as previous

SCENE = "v3-22-cafe"
PROMPT = "Prépare la table pour le café de deux personnes, comme sur cette photo."
CATALOG = {**ORIGINAL, 22: Mission(PROMPT, SCENE, 640, 3840)}


def details(n: int, seed: int, engine: str, version: str) -> tuple[Mission, dict[str, str]]:
    if version != "v3.2":
        return previous(n, seed, engine, version)
    task, meta = previous(n, seed, engine, "v3")
    meta["protocol"] = "v3.2"
    if n == 22:
        task = CATALOG[22]
        folder = Path(__file__).with_name("cafe")
        h = hashlib.sha256(f"{version}/{task}/{meta['scene_sha256']}".encode())
        for name in (
            "__init__.py",
            "runtime.py",
            "scene.py",
            "interior.py",
            "judge.py",
            "brief.py",
            "reference.png",
        ):
            src = folder / name
            h.update(name.encode() + b"\0")
            h.update(
                src.read_bytes()
                if name.endswith(".png")
                else src.read_text(encoding="utf-8").encode()
            )
        meta["scene_sha256"] = h.hexdigest()
    return task, meta
