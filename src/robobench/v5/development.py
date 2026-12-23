"""Local-only development scene. No model or benchmark session is started."""

import os
import time
from contextlib import closing
from pathlib import Path
from typing import Any

from robobench.api import Data, Level
from robobench.ipc import Engine, Server
from robobench.journal import append, record, save
from robobench.launch import hardware

from . import VERSION, WEEDING
from .record import fingerprint
from .runtime import Rig


def serve(folder: Path, seed: int, port: int, level: Level, headless: bool) -> None:
    save(
        folder / "config.json",
        dict(
            **hardware("mujoco"),
            protocol=VERSION,
            mission=30,
            scene=WEEDING.scene,
            seed=seed,
            prompt=WEEDING.prompt,
            agent="development",
            level=level,
            experiment=False,
            scene_sha256=fingerprint(seed),
        ),
    )
    with closing(Rig(seed)) as rig:
        if not headless:
            from mujoco import viewer

            rig.viewer = viewer.launch_passive(rig.m, rig.d)
            rig.viewer.opt.geomgroup[3] = 0
            rig.viewer.cam.lookat[:] = (0.54, 0.65, 0.41)
            rig.viewer.cam.distance = 3.6
            rig.viewer.cam.azimuth = 127.0
            rig.viewer.cam.elevation = -37.0

        def log(name: str, args: Data, reply: Data) -> None:
            rig.actions += 1
            record(folder, rig.actions, name, args, reply.get("result", reply), rig.elapsed)

        def sample(row: dict[str, Any]) -> None:
            append(folder / "truth.jsonl", **row)

        rig.sample_log = sample
        sample(rig.snapshot())
        engine = Engine(rig, level, os.getenv("ROBOBENCH_TOKEN", ""), log)
        with Server(engine, port) as server:
            server.start()
            try:
                save(folder / "ready.json", dict(port=server.server_address[1]))
                while rig.is_running() and not (folder / "end").exists():
                    start = time.monotonic()
                    engine.tick()
                    time.sleep(max(0.0, 0.01 - (time.monotonic() - start)))
            except KeyboardInterrupt:
                pass
            finally:
                server.shutdown()
                save(
                    folder / "development.json",
                    dict(actions=rig.actions, sim_seconds=rig.elapsed, **rig.verdict()),
                )
