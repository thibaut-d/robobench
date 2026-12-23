"""Run an isolated simulation with MuJoCo or the NVIDIA standalone interpreter."""

import json
import os
import struct
import sys
import time
from pathlib import Path
from typing import BinaryIO, Protocol

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from robobench.api import Data
from robobench.ipc import Backend, Engine, Server
from robobench.journal import append, record, save
from robobench.scenes import CHALLENGES, palette


class Simulator(Backend, Protocol):
    def is_running(self) -> bool: ...
    def snapshot(self) -> Data: ...
    def disturb(self) -> None: ...
    def close(self) -> None: ...


class Trace:
    """A private, simulation-time trace including motion during blocking commands."""

    def __init__(self, folder: Path, cfg: Data) -> None:
        self.path = folder / "truth.jsonl"
        self.last: float | None = None
        self.moved = False
        self.before_disturbance: list[float] | None = None
        self.poses: BinaryIO | None = None
        self.last_time = 0.0
        self.indicators: dict[str, list[float]] | None = None
        self.colors = palette(cfg["seed"]) if cfg["scene"] == "room" else None

    def sample(self, sim: Simulator, force: bool = False) -> None:
        # Some engines also step during construction, before all sensors are ready.
        if self.last is None and not force:
            return
        sample = sim.snapshot()
        if self.last is None or force or sample["time"] - self.last >= 0.095:
            if self.before_disturbance is not None:
                sample["before_disturbance"] = self.before_disturbance
            append(self.path, **sample, moved=self.moved, colors=self.colors)
            self.last = sample["time"]


def create(cfg: Data, trace: Trace) -> Simulator:
    """Import only the selected simulator in its own Python environment."""
    if cfg["engine"] == "mujoco":
        from robobench.mj import Simulator as MuJoCo
        from robobench.protocol32 import SCENE
        from robobench.v3.catalog import SCENES
        from robobench.v4.catalog import SCENES as old_cells
        from robobench.v41.catalog import SCENES as cells

        V4 = old_cells | cells

        def save_pose(robot: MuJoCo) -> None:
            if trace.poses:
                trace.last_time = float(robot.d.time)
                trace.poses.write(struct.pack("<d", robot.d.time))
                trace.poses.write(robot.d.qpos.astype("<f8", copy=False).tobytes())
                if cfg["scene"] in V4:
                    names = getattr(getattr(robot, "task", None), "LIGHTS", ())
                    colors = {k: robot.m.geom(k).rgba.tolist() for k in names}
                    if colors != trace.indicators:
                        append(
                            trace.path.parent / "lights.jsonl", time=trace.last_time, rgba=colors
                        )
                        trace.indicators = colors

        class TracedMuJoCo(MuJoCo):
            def step(self) -> None:
                super().step()
                save_pose(self)
                trace.sample(self)

        robot: MuJoCo
        if cfg["scene"] in V4 or cfg["scene"] in SCENES or cfg["scene"] == SCENE:
            from robobench.v3.runtime import Rig

            class TracedRig(Rig):
                def step(self) -> None:
                    if self.failed:
                        return
                    super().step()
                    save_pose(self)

            rig: Rig
            if cfg["scene"] in V4:
                from robobench.v42.cells import Rig as Workcell

                class TracedCell(Workcell):
                    def step(self) -> None:
                        if not self.failed:
                            super().step()
                            save_pose(self)

                version = "v4.1" if cfg["scene"] in cells else "v4"
                if cfg.get("protocol") in ("v4.2", "v4.3") and cfg["scene"] in cells:
                    version = "v4.2"
                rig = TracedCell(V4[cfg["scene"]], cfg["seed"], version=version)
            elif cfg["scene"] == SCENE:
                from robobench.cafe.runtime import Cafe

                class TracedCafe(Cafe):
                    def step(self) -> None:
                        if self.failed:
                            return
                        super().step()
                        save_pose(self)
                        # The development server runs indefinitely, without a judge.
                        if not self.warming and not cfg.get("experiment"):
                            self.record.clear()
                            self.samples.clear()

                rig = TracedCafe(cfg["seed"])
            elif cfg.get("protocol") in ("v4.2", "v4.3") and SCENES[cfg["scene"]] in (24, 27, 29):
                from robobench.v42.advanced import Rig as Advanced
                from robobench.v43.visitor import Rig as Crossing

                class TracedAdvanced(Advanced):
                    def step(self) -> None:
                        if not self.failed:
                            super().step()
                            save_pose(self)

                class TracedCrossing(Crossing):
                    def step(self) -> None:
                        if not self.failed:
                            super().step()
                            save_pose(self)

                advanced_type = TracedCrossing if cfg["protocol"] == "v4.3" else TracedAdvanced
                rig = advanced_type(SCENES[cfg["scene"]], cfg["seed"])
            else:
                rig = TracedRig(SCENES[cfg["scene"]], cfg["seed"])
            rig.sample_log = lambda sample: append(trace.path, **sample)
            rig.hit_log = lambda hit: append(trace.path.parent / "hits.jsonl", **hit)
            if not cfg["headless"]:
                from mujoco import viewer

                rig.viewer = viewer.launch_passive(rig.m, rig.d)
                rig.viewer.opt.geomgroup[3] = 0
                rig.viewer.sync()
            robot = rig
        else:
            robot = TracedMuJoCo(cfg["scene"], cfg["seed"], cfg["headless"])
        if cfg.get("record_poses"):
            folder = trace.path.parent
            save(folder / "poses.json", dict(nq=robot.m.nq, format="<f8", fields=["time", "qpos"]))
            trace.poses = (folder / "poses.bin").open("xb", buffering=65536)
            save_pose(robot)
        return robot

    if cfg["engine"] != "isaac":
        raise ValueError("Moteur inconnu")

    from robobench.isaac import Simulator as Isaac

    class TracedIsaac(Isaac):
        def step(self) -> None:
            super().step()
            trace.sample(self)

        def is_running(self) -> bool:
            return bool(self.app.is_running())

        def disturb(self) -> None:
            from isaacsim.core.experimental.prims import RigidPrim

            from robobench.isaac.runtime import DT

            cube = RigidPrim("/World/Playground/red1")
            cube.apply_forces([[0.06 * 1.25 / DT, 0.0, 0.0]])
            self.step()

    return TracedIsaac(cfg["scene"], cfg["seed"], cfg["headless"])


def run(cfg: Data) -> None:
    token = os.environ.pop("ROBOBENCH_TOKEN", "")
    isolated = cfg["experiment"]
    if isolated and not token:
        raise ValueError("Token requis")
    folder = Path(cfg["folder"])
    trace = Trace(folder, cfg)
    sim = create(cfg, trace)
    count = 0
    progress = 0
    standard = cfg.get("protocol") in ("v4.2", "v4.3")
    views = folder / "observations.jsonl"
    if standard and cfg.get("mission") in (3, 10):
        views.touch(exist_ok=False)
    tick_start = trace.last_time

    def track(name: str, args: Data, response: Data) -> None:
        nonlocal count, progress
        count += 1
        if trace.poses:
            trace.poses.flush()
            append(folder / "starts.jsonl", index=count, sim_time=tick_start)
        record(folder, count, name, args, response.get("result", response), sim.snapshot()["time"])
        if standard:
            if name == "stop" or "result" not in response:
                return
            if name == "observe" and cfg.get("mission") in (3, 10):
                from robobench.mj import Simulator as MuJoCo
                from robobench.v42.evidence import observation

                assert isinstance(sim, MuJoCo)
                append(views, **observation(sim, args["camera"], trace.before_disturbance))
        progress += 1
        if cfg.get("disturb_at") == progress:
            if standard:
                trace.before_disturbance = sim.snapshot()["objects"]["red1"]
            sim.disturb()
            trace.moved = True

    try:
        engine = Engine(sim, cfg["level"], token, track)
        with Server(engine, cfg["port"]) as server:
            trace.sample(sim, True)
            server.start()
            try:
                save(folder / "ready.json", {"port": server.server_address[1]})
                print("Robobench ready", cfg["engine"], server.server_address, flush=True)
                start = time.monotonic()
                end = folder / "end"
                while sim.is_running() and not end.exists():
                    now = time.monotonic()
                    if isolated and now - start > cfg["max_seconds"] + 10:
                        break
                    previous = count
                    if trace.poses:
                        tick_start = trace.last_time
                    try:
                        engine.tick()
                    except RuntimeError:
                        if not getattr(sim, "failed", None):
                            raise
                    if getattr(sim, "failed", None):
                        (folder / "safety-stop").touch()
                        break
                    # One idle step is 10 ms in MuJoCo. Commands run at solver speed.
                    if cfg["engine"] == "mujoco" and previous == count:
                        remaining = now + 0.01 - time.monotonic()
                        if remaining > 0:
                            time.sleep(remaining)
                if isolated and sim.is_running():
                    v3 = cfg["scene"].startswith(("v3-", "v4-"))
                    settle = 2.15 if v3 or cfg["scene"] in CHALLENGES else 0.65
                    target = sim.snapshot()["time"] + (5.15 if cfg["scene"] == "v3-29" else settle)
                    while sim.snapshot()["time"] < target and not getattr(sim, "failed", None):
                        try:
                            sim.step()
                        except RuntimeError:
                            if not getattr(sim, "failed", None):
                                raise
                    trace.sample(sim, True)
                    if v3:
                        from robobench.v3.__main__ import dump
                        from robobench.v3.runtime import Rig

                        assert isinstance(sim, Rig)
                        answer = folder / "answer.json"
                        if sim.number == 25 and answer.exists():
                            sim.extra["missing"] = json.loads(
                                answer.read_text(encoding="utf-8")
                            ).get("missing")
                        # The safety stop already latched the contact. Preserve distance,
                        # timing and the other diagnostics without advancing the simulation.
                        verdict = sim.verdict()
                        if sim.number in (26, 28) and not cfg["scene"].startswith("v4-"):
                            from robobench.science.grading import delivery_ok

                            verdict["delivery_ok"] = delivery_ok(sim)
                        if sim.failed:
                            verdict.update(success=False, reason=sim.failed)
                        save(
                            folder / "verdict.json",
                            dict(
                                mission=sim.number,
                                seed=sim.seed,
                                scene_sha256=cfg["scene_sha256"],
                                verdict=json.loads(dump(verdict)),
                            ),
                        )
                    (folder / "settled").touch()
            finally:
                server.shutdown()
                sim.execute("stop", {}, lambda: False)
    finally:
        if trace.poses:
            trace.poses.close()
        sim.close()


if __name__ == "__main__":
    run(json.loads(os.environ.pop("ROBOBENCH_SETTINGS")))
