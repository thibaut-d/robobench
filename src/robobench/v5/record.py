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

from . import VERSION, WEEDING
from .field import WEEDS
from .reference import reference
from .runtime import Rig


def fingerprint(seed: int) -> str:
    h = hashlib.sha256(details(20, seed, "mujoco", "v4.3")[1]["scene_sha256"].encode())
    for name in ("__init__", "field", "runtime", "reference"):
        h.update(Path(__file__).with_name(name + ".py").read_text("utf8").encode())
    return h.hexdigest()


class Recorder(Rig):
    def __init__(self, seed: int):
        super().__init__(seed)
        self.poses = [self.d.qpos.copy()]
        self.events = [(0, "Inspection des deux rangs")]

    def step(self) -> None:
        super().step()
        if not self.warming:
            self.poses.append(self.d.qpos.copy())
            desc = self.extra["caption"]
            if self.events[-1][1] != desc:
                self.events.append((self.frames, desc))


def run(seed: int, out: Path, images: bool) -> Data:
    out.mkdir(exist_ok=True, parents=True)
    if any(out.glob("30*")):
        raise FileExistsError(out)
    start = time.monotonic()
    stamp = fingerprint(seed)
    with closing(Recorder(seed)) as r, (out / "30-actions.jsonl").open("x", encoding="utf8") as log:

        def save(e: Data) -> None:
            if "image" in e and images:
                (out / f"30-view-{e['index']:03}.png").write_bytes(base64.b64decode(e["image"]))
            print(dump({k: v for k, v in e.items() if k != "image"}), file=log, flush=True)

        r.action_log = save
        error = None
        try:
            reference(r)
        except (RuntimeError, ValueError) as exc:
            error = str(exc)
        result = r.verdict()
        views = r.extra.get("views", [])
        # A later sighting in the basket cannot qualify the original approach.
        seen = {
            k
            for k, v in zip(WEEDS, (v for v in views if v["camera"] == "wrist"), strict=False)
            if k in v["visible"]
        }
        if error or set(WEEDS) - seen or time.monotonic() - start > WEEDING.max_seconds:
            result["success"] = False
        poses = out / "30.npz"
        np.savez(poses, q=np.asarray(r.poses))
        with poses.open("rb") as f:
            sha = hashlib.file_digest(f, "sha256").hexdigest()
        state = dict(
            mission=30,
            protocol=VERSION,
            controller="reference",
            seed=seed,
            prompt=WEEDING.prompt,
            scene_sha256=stamp,
            poses_sha256=sha,
            frequency=100,
            events=r.events,
            actions=r.actions,
            sim_seconds=r.elapsed,
            wall_seconds=time.monotonic() - start,
            views=views,
            stations=r.at,
            error=error,
            last_hit=r.last_hit,
            **hardware("mujoco"),
            **result,
        )
        (out / "30.json").write_text(dump(state), encoding="utf8")
        (out / "30-trace.jsonl").write_text(
            "".join(dump(s) + "\n" for s in r.samples), encoding="utf8"
        )
        print(result, error, r.last_hit, flush=True)
        return state
