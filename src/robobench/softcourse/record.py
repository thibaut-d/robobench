"""Local force fixture. One physical pass, private trace and offline replay."""

import base64
import hashlib
import time
from contextlib import closing
from pathlib import Path

import numpy as np

from robobench.api import Camera, Data
from robobench.launch import hardware
from robobench.showcase.media import digest
from robobench.softbench.record import Trace as BaseTrace
from robobench.softbench.record import fingerprint as base_fingerprint
from robobench.softbench.scene import MASS
from robobench.v3.__main__ import dump

from . import MISSIONS, VERSION
from .judge import evaluate
from .reference import reference
from .runtime import Rig


def fingerprint(n: int, seed: int) -> str:
    h = hashlib.sha256(f"{VERSION}:{n}:{seed}:{base_fingerprint()}".encode())
    for name in ("__init__", "judge", "runtime", "reference", "scene", "record"):
        h.update(Path(__file__).with_name(name + ".py").read_text("utf8").encode())
    return h.hexdigest()


class Trace(BaseTrace):
    r: Rig

    def tick(self) -> None:
        r = self.r
        self.q.append(r.d.qpos.copy())
        self.rows.append(
            dict(
                t=r.frames / 100,
                i=self.i,
                phase=self.stage,
                width_mm=r.width,
                **r.force(),
                peak_n=r.step_peak,
                compression=(1 - self.width() / self.rest).tolist() + [0.0] * len(r.rigid),
                pad_z=float(r.d.geom_xpos[r.edges, 2].mean()),
                touched=sorted(map(int, r.contacts)),
                bilateral=[int(k) for k, v in r.contacts.items() if len(v) == 2],
                centres=r.centres(),
                **({"board_up": [float(r.d.xmat[b, 8]) for b in r.rigid]} if r.rigid else {}),
                wrench=r.d.sensordata.tolist(),
                collisions=r.collisions,
            )
        )


def run(n: int, seed: int, folder: Path, images: bool = True) -> Data:
    folder.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    stamp = fingerprint(n, seed)
    mission = MISSIONS[n]
    with closing(Rig(n, seed)) as rig:
        trace = Trace(rig)

        def observe(camera: str) -> None:
            if images:
                cam: Camera = "mast" if camera == "mast" else "wrist"
                reply = rig.robot.observe(cam)
                (folder / f"{rig.frames}-{cam}.png").write_bytes(base64.b64decode(reply["image"]))

        error = None
        try:
            reference(rig, trace.phase, observe)
        except (RuntimeError, ValueError, TimeoutError) as exc:
            error = str(exc)
        result = evaluate(n, seed, trace.rows)
        elapsed = time.monotonic() - start
        warnings = rig.d.warning.number.tolist()
        success = bool(
            not error
            and not rig.collisions
            and not rig.contacts
            and not any(warnings)
            and result["physical_success"]
            and rig.actions <= mission.max_actions
            and elapsed <= mission.max_seconds
        )
        poses = folder / "course.npz"
        np.savez(poses, q=np.asarray(trace.q))
        log = folder / "trace.jsonl"
        log.write_text("".join(dump(s) + "\n" for s in trace.rows), "utf8")
        meta = dict(
            version=VERSION,
            mission=n,
            seed=seed,
            scene=mission.scene,
            prompt=mission.prompt,
            controller="reference",
            **hardware("mujoco"),
            mass_kg=MASS,
            frequency=100,
            sim_seconds=rig.frames / 100,
            wall_seconds=elapsed,
            actions=rig.actions,
            scene_sha256=stamp,
            poses_sha256=digest(poses),
            trace_sha256=digest(log),
            success=success,
            collisions=rig.collisions,
            last_hit=rig.last_hit,
            warnings=warnings,
            error=error,
            **result,
        )
        (folder / "course.json").write_text(dump(meta), "utf8")
        print(folder, success, error, rig.last_hit, rig.frames, flush=True)
        return meta
