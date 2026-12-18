"""Orchestrate one independent Kit process per seed."""

import json
import os
import secrets
import subprocess
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .api import Data, Robot
from .ipc import Client
from .journal import save


def directory(runs: Path) -> Path:
    folder = (runs / (time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:10])).resolve()
    folder.mkdir(mode=0o700, parents=True)
    return folder


def command(root: Path) -> list[str]:
    path = root.resolve() / ("python.bat" if os.name == "nt" else "python.sh")
    if not path.is_file():
        raise FileNotFoundError(f"Lanceur Isaac Sim absent : {path}")
    return [str(path), str(Path(__file__).with_name("worker.py"))]


def environment(cfg: Data, folder: Path, token: str) -> dict[str, str]:
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in {"VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME"}
        and not k.endswith(("_KEY", "_TOKEN", "_SECRET"))
    }
    env["ROBOBENCH_SETTINGS"] = json.dumps({**cfg, "folder": str(folder)})
    env["ROBOBENCH_TOKEN"] = token
    return env


def develop(root: Path, folder: Path, cfg: Data) -> None:
    save(folder / "config.json", cfg)
    subprocess.run(
        command(root), env=environment(cfg, folder, os.getenv("ROBOBENCH_TOKEN", "")), check=True
    )


@contextmanager
def session(root: Path, folder: Path, cfg: Data) -> Iterator[Robot]:
    token = secrets.token_urlsafe(32)
    ready = folder / "ready.json"
    with (folder / "engine.log").open("wb") as log:
        proc = subprocess.Popen(
            command(root), env=environment(cfg, folder, token), stdout=log, stderr=subprocess.STDOUT
        )
        try:
            until = time.monotonic() + 600
            while not ready.exists():
                if proc.poll() is not None or time.monotonic() > until:
                    raise RuntimeError("Échec du démarrage Isaac, voir engine.log")
                time.sleep(0.2)
            port = json.loads(ready.read_text(encoding="utf-8"))["port"]
            yield Robot(Client(port, token), cfg["level"])
        finally:
            (folder / "end").touch()
            try:
                proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                        check=False,
                        stdout=log,
                        stderr=subprocess.STDOUT,
                    )
                else:
                    proc.terminate()
                proc.wait(timeout=10)
        if proc.returncode or not (folder / "settled").exists():
            raise RuntimeError("Arrêt incomplet du simulateur")
