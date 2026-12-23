"""Private, 100 Hz qualification of v4 workcells. No public client is invoked."""

import argparse
import hashlib
import time
from contextlib import closing
from pathlib import Path

import numpy as np

from robobench.api import Data
from robobench.launch import hardware
from robobench.v3.__main__ import dump, preview
from robobench.v43.catalog import details
from robobench.v43.cells import Rig

from .catalog import MODULES


class Recorder(Rig):
    def __init__(self, n: int, seed: int, version: str = "v4"):
        super().__init__(n, seed, version=version)
        self.lamps = list(getattr(self.task, "LIGHTS", ()))
        self.colors: list[np.ndarray] = []
        self.poses: list[np.ndarray] = []
        self.events: list[tuple[int, str]] = []
        self.capture()

    def capture(self) -> None:
        self.poses.append(self.d.qpos.copy())
        if self.lamps:
            self.colors.append(np.array([self.m.geom(k).rgba.copy() for k in self.lamps]))
        label = self.extra.get("caption", "")
        if not self.events or self.events[-1][1] != label:
            self.events.append((self.frames, label))

    def step(self) -> None:
        super().step()
        if not self.warming:
            self.capture()


def reference(r: Rig) -> None:
    """Unfold in the near aisle before reaching across the trolley rail."""
    if r.number == 26 and r.d.body("water0").xpos[0] > 0.8:
        r.extra["caption"] = "Dégagement au-dessus du convoyeur"
        r.move(0.647, -0.344, 0.998)
    r.task.reference(r)
    r.wait(2.15)


def run(n: int, seed: int, out: Path, images: bool = False, version: str = "v4") -> Data:
    t = time.monotonic()
    task, meta = details(n, seed, "mujoco", version)
    out.mkdir(exist_ok=True, parents=True)
    file = out / f"{n}.json"
    if file.exists() or any(out.glob(f"{n}-*.jsonl")) or (out / f"{n}.npz").exists():
        raise FileExistsError(file)
    with (
        closing(Recorder(n, seed, version)) as r,
        (out / f"{n}-actions.jsonl").open("w", encoding="utf-8") as log,
        (out / f"{n}-hits.jsonl").open("w", encoding="utf-8") as hits,
    ):

        def action(e: Data) -> None:
            entry = {k: v for k, v in e.items() if k != "image"}
            print(dump(entry), file=log, flush=True)
            if "error" in e or e["name"] == "open_gripper":
                print(
                    n, r.frames, entry["contacts"], r.collisions, r.extra.get("caption"), flush=True
                )

        r.action_log = action
        r.hit_log = lambda h: print(dump(h), file=hits, flush=True)
        if images:
            preview(r, out, "start")
        try:
            reference(r)
            result = r.verdict()
        except RuntimeError as err:
            result = dict(success=False, error=str(err))
            if version in ("v4.1", "v4.2", "v4.3"):
                result.update(r.sensor_log.metrics())
            print("Arrêt", n, r.elapsed, r.last_hit, err, flush=True)
        if images:
            preview(r, out, "end")
        if len(r.poses) != r.frames + 1:
            raise ValueError("Échantillon manquant")
        state = dict(
            mission=n,
            seed=seed,
            controller="reference",
            **hardware("mujoco"),
            **meta,
            prompt=task.prompt,
            sim_seconds=r.elapsed,
            wall_seconds=time.monotonic() - t,
            actions=r.actions,
            grasped=sorted(r.grasped),
            last_hit=r.last_hit,
            initial=r.initial,
            final=r.snapshot(),
            lifts=r.lifts,
            events=r.events,
            lamps=r.lamps,
            frequency=100,
        )
        state.update(result)
        state.update(collisions=r.collisions)
        if n == 25:
            state["missing"] = r.extra.get("missing")
        if r.actions > task.max_actions:
            state.update(success=False, error="Budget d'actions dépassé")
        samples = out / f"{n}.npz"
        np.savez(samples, q=np.asarray(r.poses), lights=np.asarray(r.colors))
        with samples.open("rb") as stream:
            state["poses_sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
        (out / f"{n}-trace.jsonl").write_text(
            "".join(dump(s) + "\n" for s in r.samples), encoding="utf-8"
        )
        file.write_text(dump(state), encoding="utf-8")
        print(dump(result), r.actions, r.collisions, r.elapsed, flush=True)
        return state


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("n", type=int, choices=list(MODULES))
    p.add_argument("--out", type=Path, default=Path("reports/v4"))
    p.add_argument("--seed", type=int, choices=(42, 43), default=42)
    a = p.parse_args()
    if not run(a.n, a.seed, a.out)["success"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
