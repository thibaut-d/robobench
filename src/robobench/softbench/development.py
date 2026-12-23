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

from . import PROMPT, SCENE
from .record import fingerprint
from .runtime import Rig
from .tools import check


def serve(folder: Path, port: int, level: Level, headless: bool) -> None:
    host(
        folder,
        port,
        level,
        headless,
        Rig(),
        dict(
            protocol="lab",
            mission=None,
            scene=SCENE,
            seed=None,
            prompt=PROMPT,
            scene_sha256=fingerprint(),
        ),
    )


def host(
    folder: Path,
    port: int,
    level: Level,
    headless: bool,
    station: Rig,
    config: Data,
    *,
    max_actions: int = 250,
    max_seconds: int = 1200,
) -> float:
    save(
        folder / "config.json",
        dict(
            **hardware("mujoco"),
            **config,
            agent="development",
            level=level,
            experiment=False,
        ),
    )
    with closing(station) as rig:
        if not headless:
            from mujoco import viewer

            rig.viewer = viewer.launch_passive(rig.m, rig.d)
            rig.viewer.opt.geomgroup[3] = 0
            rig.viewer.cam.lookat[:] = (0.6, 0.0, 0.75)
            rig.viewer.cam.distance = 3.6
            rig.viewer.cam.azimuth = 127.0
            rig.viewer.cam.elevation = -37.0

        def log(name: str, args: Data, reply: Data) -> None:
            rig.actions += 1
            record(folder, rig.actions, name, args, reply.get("result", reply), rig.frames / 100)

        def sample(row: dict[str, Any]) -> None:
            append(folder / "truth.jsonl", **row)

        recorder = rig.record

        def tick() -> None:
            if recorder is not None:
                recorder()
            if rig.frames % 10 == 0:
                sample(rig.snapshot())

        rig.record = tick
        sample(rig.snapshot())
        engine = Engine(rig, level, os.getenv("ROBOBENCH_TOKEN", ""), log, validator=check)
        with Server(engine, port) as server:
            server.start()
            opened = time.monotonic()
            elapsed = 0.0
            try:
                save(folder / "ready.json", dict(port=server.server_address[1]))
                deadline = opened + max_seconds
                while (
                    time.monotonic() < deadline
                    and rig.actions < max_actions
                    and rig.is_running()
                    and not (folder / "end").exists()
                ):
                    start = time.monotonic()
                    if engine.active or engine.stop:
                        engine.tick()
                        elapsed = time.monotonic() - opened
                    elif rig.viewer is not None:
                        rig.viewer.sync()
                    time.sleep(max(0.0, 0.01 - (time.monotonic() - start)))
            except KeyboardInterrupt:
                pass
            finally:
                server.shutdown()
                save(
                    folder / "development.json",
                    dict(
                        actions=rig.actions, sim_seconds=rig.frames / 100, collisions=rig.collisions
                    ),
                )
            return elapsed
