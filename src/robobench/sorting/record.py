"""Private v5 development recording. No model or remote service."""

import base64
import hashlib
import time
from contextlib import closing
from pathlib import Path

import numpy as np

from robobench.api import Data
from robobench.launch import hardware
from robobench.v3.__main__ import dump
from robobench.v43.catalog import details

from . import MISSION, VERSION
from .reference import reference
from .runtime import Rig


def fingerprint(seed: int) -> str:
    h = hashlib.sha256(details(21, seed, "mujoco", "v4.3")[1]["scene_sha256"].encode())
    for name in ("__init__", "scene", "line", "tools", "runtime", "score", "reference"):
        h.update(Path(__file__).with_name(name + ".py").read_text("utf8").encode())
    return h.hexdigest()


class Recorder(Rig):
    def __init__(self, seed: int):
        if seed != 42:
            raise ValueError("Lot fixe, graine 42")
        super().__init__()
        self.poses = [self.d.qpos.copy()]
        self.events = [(0, "Tri des emballages sur tapis")]

    def step(self) -> None:
        super().step()
        if not self.warming:
            self.poses.append(self.d.qpos.copy())
            desc = self.extra["caption"]
            if self.events[-1][1] != desc:
                self.events.append((self.frames, desc))


def run(seed: int, out: Path, images: bool) -> Data:
    out.mkdir(exist_ok=True, parents=True)
    if any(out.glob("31*")):
        raise FileExistsError(out)
    start = time.monotonic()
    stamp = fingerprint(seed)
    with closing(Recorder(seed)) as r, (out / "31-actions.jsonl").open("x", encoding="utf8") as log:

        def save(e: Data) -> None:
            if "image" in e and images:
                (out / f"31-view-{e['index']:03}.png").write_bytes(base64.b64decode(e["image"]))
            print(dump({k: v for k, v in e.items() if k != "image"}), file=log, flush=True)

        r.action_log = save
        error = None
        try:
            reference(r, images)
        except (RuntimeError, ValueError) as exc:
            error = str(exc)
        result = r.verdict()
        if error or time.monotonic() - start > MISSION.max_seconds:
            result["success"] = False
        poses = out / "31.npz"
        np.savez(poses, q=np.asarray(r.poses))
        with poses.open("rb") as f:
            sha = hashlib.file_digest(f, "sha256").hexdigest()
        state = dict(
            mission=31,
            protocol=VERSION,
            controller="reference",
            seed=seed,
            prompt=MISSION.prompt,
            scene_sha256=stamp,
            poses_sha256=sha,
            frequency=100,
            events=r.events,
            actions=r.actions,
            sim_seconds=r.elapsed,
            wall_seconds=time.monotonic() - start,
            destinations=r.dest,
            belt=r.belt.status(),
            error=error,
            last_hit=r.last_hit,
            **hardware("mujoco"),
            **result,
        )
        (out / "31.json").write_text(dump(state), encoding="utf8")
        (out / "31-trace.jsonl").write_text(
            "".join(dump(s) + "\n" for s in r.samples), encoding="utf8"
        )
        print(result, error, r.last_hit, flush=True)
        return state
