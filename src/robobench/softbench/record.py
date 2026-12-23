"""Local force fixture. One physical pass, private trace and offline replay."""

import argparse
import base64
import hashlib
import time
from contextlib import closing
from pathlib import Path

import numpy as np

from robobench.api import Camera, Data
from robobench.launch import hardware
from robobench.showcase.media import digest
from robobench.v3.__main__ import dump

from . import PROMPT, SCENE
from .reference import reference
from .runtime import Rig
from .scene import DEST, MASS, NAMES, TOP, YOUNG, Y


def fingerprint() -> str:
    h = hashlib.sha256()
    for name in ("__init__", "tools", "runtime", "reference", "scene", "record"):
        h.update(Path(__file__).with_name(name + ".py").read_text("utf8").encode())
    return h.hexdigest()


class Trace:
    def __init__(self, r: Rig):
        self.r = r
        self.i = 0
        self.stage = "init"
        self.q: list[np.ndarray] = []
        self.rows: list[Data] = []
        y = r.vertices[0, :, 1]
        self.left = y > y.max() - 0.0005
        self.right = y < y.min() + 0.0005
        self.rest = self.width()
        self.tick()
        r.record = self.tick

    def width(self) -> np.ndarray:
        v = self.r.vertices
        return np.linalg.norm(v[:, self.left].mean(axis=1) - v[:, self.right].mean(axis=1), axis=1)

    def phase(self, i: int, stage: str) -> None:
        self.i, self.stage = i, stage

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
                compression=(1 - self.width() / self.rest).tolist(),
                bilateral=[int(k) for k, v in r.contacts.items() if len(v) == 2],
                centres=r.vertices.mean(axis=1).tolist(),
                wrench=r.d.sensordata.tolist(),
                collisions=r.collisions,
            )
        )

    def report(self) -> list[Data]:
        result = []
        for i, y in enumerate(Y):
            rows = [s for s in self.rows if s["i"] == i]
            probe = [s for s in rows if s["phase"] == "probe"]
            carried = [s for s in rows if s["phase"] == "transfer"]
            if not carried or not probe:
                continue
            last = np.asarray([s["centres"][i] for s in self.rows[-50:]])
            delta = float(np.linalg.norm(last[-1, :2] - [DEST, y]))
            stable = bool(
                np.ptp(last, axis=0).max() < 0.001 and abs(last[-1, 2] - TOP - 0.026) < 0.003
            )
            force = float(carried[-1]["target_n"])
            actual = float(np.mean([s["mean_n"] for s in carried]))
            lift = min(s["centres"][i][2] for s in carried) - TOP - 0.026
            held = all(
                s["bilateral"] == [i] for s in rows if s["phase"] in ("lift", "transfer", "lower")
            )
            strain = max(s["compression"][i] for s in self.rows)
            recovered = abs(self.rows[-1]["compression"][i]) < 0.02
            peak = max(s["peak_n"] for s in rows)
            good = bool(
                stable
                and recovered
                and held
                and delta < 0.01
                and lift > 0.12
                and strain <= 0.20
                and abs(actual - force) < 0.10 * force
            )
            result.append(
                dict(
                    name=NAMES[i],
                    young_pa=YOUNG[i],
                    probe_width_mm=probe[-1]["width_mm"],
                    probe_measured_n=probe[-1]["filtered_n"],
                    target_n=force,
                    transfer_mean_n=actual,
                    peak_n=peak,
                    peak_compression_pct=100 * strain,
                    min_transfer_lift_m=lift,
                    error_mm=1000 * delta,
                    stable=stable,
                    bilateral=held,
                    recovered=recovered,
                    success=good,
                )
            )
        return result


def run(folder: Path, images: bool = True) -> Data:
    folder.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    stamp = fingerprint()
    with closing(Rig()) as rig:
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
        result = trace.report()
        warnings = rig.d.warning.number.tolist()
        success = bool(
            not error
            and not rig.collisions
            and not rig.contacts
            and not any(warnings)
            and len(result) == 5
            and all(s["success"] for s in result)
        )
        poses = folder / "bench.npz"
        np.savez(poses, q=np.asarray(trace.q))
        log = folder / "trace.jsonl"
        log.write_text("".join(dump(s) + "\n" for s in trace.rows), "utf8")
        meta = dict(
            scene=SCENE,
            prompt=PROMPT,
            controller="reference",
            **hardware("mujoco"),
            mass_kg=MASS,
            frequency=100,
            sim_seconds=rig.frames / 100,
            wall_seconds=time.monotonic() - start,
            actions=rig.actions,
            scene_sha256=stamp,
            poses_sha256=digest(poses),
            trace_sha256=digest(log),
            success=success,
            collisions=rig.collisions,
            last_hit=rig.last_hit,
            warnings=warnings,
            error=error,
            samples=result,
        )
        (folder / "bench.json").write_text(dump(meta), "utf8")
        print(folder, success, error, rig.last_hit, rig.frames, flush=True)
        return meta


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--no-images", action="store_true")
    args = p.parse_args()
    if not run(args.folder, not args.no_images)["success"]:
        raise SystemExit(1)
