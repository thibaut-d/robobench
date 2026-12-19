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
        self.poses: BinaryIO | None = None
        self.last_time = 0.0
        self.colors = palette(cfg["seed"]) if cfg["scene"] == "room" else None

    def sample(self, sim: Simulator, force: bool = False) -> None:
        # Some engines also step during construction, before all sensors are ready.
        if self.last is None and not force:
            return
        sample = sim.snapshot()
        if self.last is None or force or sample["time"] - self.last >= 0.095:
            append(self.path, **sample, moved=self.moved, colors=self.colors)
            self.last = sample["time"]


def create(cfg: Data, trace: Trace) -> Simulator:
    """Import only the selected simulator in its own Python environment."""
    if cfg["engine"] == "mujoco":
        from robobench.mj import Simulator as MuJoCo

        class TracedMuJoCo(MuJoCo):
            def save_pose(self) -> None:
                if trace.poses:
                    trace.last_time = float(self.d.time)
                    trace.poses.write(struct.pack("<d", self.d.time))
                    trace.poses.write(self.d.qpos.astype("<f8", copy=False).tobytes())

            def step(self) -> None:
                super().step()
                self.save_pose()
                trace.sample(self)

        robot = TracedMuJoCo(cfg["scene"], cfg["seed"], cfg["headless"])
        if cfg.get("record_poses"):
            folder = trace.path.parent
            save(folder / "poses.json", dict(nq=robot.m.nq, format="<f8", fields=["time", "qpos"]))
            trace.poses = (folder / "poses.bin").open("xb", buffering=65536)
            robot.save_pose()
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
    tick_start = trace.last_time

    def track(name: str, args: Data, response: Data) -> None:
        nonlocal count
        count += 1
        if trace.poses:
            trace.poses.flush()
            append(folder / "starts.jsonl", index=count, sim_time=tick_start)
        record(folder, count, name, args, response.get("result", response), sim.snapshot()["time"])
        if cfg.get("disturb_at") == count:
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
                    engine.tick()
                    # One idle step is 10 ms in MuJoCo. Commands run at solver speed.
                    if cfg["engine"] == "mujoco" and previous == count:
                        remaining = now + 0.01 - time.monotonic()
                        if remaining > 0:
                            time.sleep(remaining)
                if isolated and sim.is_running():
                    target = sim.snapshot()["time"] + (2.15 if cfg["scene"] in CHALLENGES else 0.65)
                    while sim.snapshot()["time"] < target:
                        sim.step()
                    trace.sample(sim, True)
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
