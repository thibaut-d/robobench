"""Standalone Isaac launcher. Execute using NVIDIA's python.bat or python.sh."""

import json
import os
import sys
import time
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from robobench.api import Data
from robobench.ipc import Engine, Server
from robobench.isaac import Simulator
from robobench.journal import append, record, save
from robobench.scenes import palette


class Traced(Simulator):
    trace: Path | None = None
    last: float = -1
    moved = False
    colors: dict[str, str] | None = None

    def sample(self, force: bool = False) -> None:
        if self.trace:
            sample = self.snapshot()
            if force or sample["time"] - self.last >= 0.095:
                append(self.trace, **sample, moved=self.moved, colors=self.colors)
                self.last = sample["time"]

    def step(self) -> None:
        super().step()
        self.sample()

    def disturb(self) -> None:
        from isaacsim.core.experimental.prims import RigidPrim

        # A lateral impulse at the cube centre, no change of pose or joint.
        from robobench.isaac.runtime import DT

        cube = RigidPrim("/World/Playground/red1")
        cube.apply_forces([[0.06 * 1.25 / DT, 0.0, 0.0]])
        self.step()
        self.moved = True


def run(cfg: Data) -> None:
    token = os.environ.pop("ROBOBENCH_TOKEN", "")
    isolated = cfg["experiment"]
    if isolated and not token:
        raise ValueError("Token requis")
    folder = Path(cfg["folder"])
    sim = Traced(cfg["scene"], cfg["seed"], cfg["headless"])
    if cfg["scene"] == "room":
        sim.colors = palette(cfg["seed"])
    count = 0

    def track(name: str, args: Data, response: Data) -> None:
        nonlocal count
        count += 1
        record(folder, count, name, args, response.get("result", response), sim.snapshot()["time"])
        if cfg.get("disturb_at") == count:
            sim.disturb()

    try:
        engine = Engine(sim, cfg["level"], token, track)
        with Server(engine, cfg["port"]) as server:
            server.start()
            sim.trace = folder / "truth.jsonl"
            sim.sample(True)
            save(folder / "ready.json", {"port": server.server_address[1]})
            print("Robobench ready", server.server_address, flush=True)
            start = time.monotonic()
            try:
                while sim.app.is_running() and not (folder / "end").exists():
                    if isolated and time.monotonic() - start > cfg["max_seconds"] + 10:
                        break
                    engine.tick()
                if isolated and sim.app.is_running():
                    target = sim.snapshot()["time"] + 0.65
                    while sim.snapshot()["time"] < target:
                        sim.step()
                    sim.sample(True)
                    (folder / "settled").touch()
            finally:
                server.shutdown()
                sim.execute("stop", {}, lambda: False)
    finally:
        sim.close()


if __name__ == "__main__":
    run(json.loads(os.environ.pop("ROBOBENCH_SETTINGS")))
