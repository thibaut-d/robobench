"""Retrieve only the two BSD model trees, pinned to a Menagerie commit."""

import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

REVISION = "c78175e250ba36b0c131b8886bdce64eb77bb22a"
BASE = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{REVISION}/"
FILES: dict[str, str] = json.loads(Path(__file__).with_name("checksums.json").read_text())


def cache() -> Path:
    return (
        Path(os.getenv("ROBOBENCH_CACHE", str(Path.home() / ".cache" / "robobench"))).resolve()
        / REVISION
    )


def digest(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verified() -> Path:
    root = cache()
    for name, expected in FILES.items():
        path = root / name
        if not path.is_file() or digest(path) != expected:
            raise RuntimeError(f"Asset manquant ou altéré ({name}). Lancer uv run robobench assets")
    return root


def fetch() -> Path:
    root = cache()

    def download(name: str) -> None:
        target = root / name
        if target.is_file() and digest(target) == FILES[name]:
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(BASE + name, timeout=60) as response:
            data = response.read(12 * 1024 * 1024)
        if hashlib.sha256(data).hexdigest() != FILES[name]:
            raise RuntimeError(f"Somme SHA-256 incorrecte : {name}")
        with NamedTemporaryFile(dir=target.parent, delete=False) as temp:
            temp.write(data)
        Path(temp.name).replace(target)

    with ThreadPoolExecutor(5) as pool:
        list(pool.map(download, FILES))
    return verified()
