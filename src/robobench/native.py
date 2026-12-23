"""One MCP experiment. The client owns the conversation and the supervisor owns the simulator."""

import threading
import time
from contextlib import ExitStack
from dataclasses import asdict
from pathlib import Path
from uuid import UUID

from .agent import FINISH
from .api import Data, Level, Robot, catalog
from .benchmark import score
from .ipc import Client, RobotError
from .journal import append, save
from .launch import EngineName, directory, hardware, session
from .protocol32 import SCENE
from .v43.catalog import details

BEGIN = {
    "name": "begin",
    "description": "Démarrer une mission et recevoir la consigne et l'image initiale.",
    "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
}


class Trial:
    def __init__(
        self,
        root: Path | None,
        runs: Path,
        mission: int,
        seed: int,
        level: Level,
        agent: str,
        model: str,
        provider: str,
        engine: EngineName = "mujoco",
        run_id: UUID | None = None,
        effort: str | None = None,
        record_poses: bool = False,
        version: str = "v2",
    ):
        if record_poses and engine != "mujoco":
            raise ValueError("Enregistrement des poses réservé à MuJoCo")
        self.record_poses = record_poses
        self.level = level
        self.root = root
        self.engine = engine
        self.runs = runs
        self.run_id = run_id
        self.task, self.scene_details = details(mission, seed, engine, version)
        self.tools = [BEGIN, *catalog(level), FINISH]
        self.state: Data = dict(
            **hardware(engine),
            **self.scene_details,
            mission=mission,
            seed=seed,
            level=level,
            agent="native/" + agent,
            model=model,
            requested_effort=effort or "unknown",
            provider=provider,
            input_tokens=None,
            output_tokens=None,
            cost_usd=None,
            collisions=None,
            success=None,
            metrics={},
            answer=None,
            actions=0,
            sim_seconds=None,
        )
        self.stack = ExitStack()
        self.robot: Robot | None = None
        self.lock = threading.Lock()
        self.closed = False

    def begin(self) -> None:
        if self.run_id is None:
            self.folder = directory(self.runs)
        else:
            self.folder = self.runs / self.run_id.hex
            self.folder.mkdir(mode=0o700, parents=True)
        cfg = dict(
            **hardware(self.engine),
            **self.scene_details,
            experiment=True,
            scene=self.task.scene,
            seed=self.state["seed"],
            headless=True,
            record_poses=self.record_poses,
            port=0,
            level=self.level,
            max_seconds=self.task.max_seconds,
            mission=self.state["mission"],
            disturb_at=30 if self.state["mission"] == 10 else None,
        )
        save(
            self.folder / "config.json",
            dict(
                simulator=cfg, task=asdict(self.task), tools=self.tools, settings=self.state.copy()
            ),
        )
        self.wall = time.monotonic()
        try:
            self.robot = self.stack.enter_context(session(self.root, self.folder, cfg))
        except Exception:
            self.closed = True
            raise RobotError("START_FAILED") from None
        self.start = time.monotonic()

    def close(self, status: str = "abandoned") -> None:
        if self.closed or not self.robot:
            return
        self.closed = True
        self.state.update(status=status, seconds=time.monotonic() - self.start)
        try:
            if self.task.scene in ("v3-25", "v4-25", "v4-41-25") and status == "finished":
                save(self.folder / "answer.json", self.state["answer"])
            self.stack.close()
            self.state.update(score(self.folder, self.state))
        except Exception:
            self.state.update(reason="Trace ou arrêt incomplet", success=None)
        self.state.update(wall_seconds=time.monotonic() - self.wall)
        save(self.folder / "result.json", self.state)

    def call(self, name: str, args: Data) -> Data:
        if name == "stop" and self.robot and not self.closed:
            return self.robot.stop()
        if not self.lock.acquire(blocking=False):
            raise RobotError("BUSY")
        try:
            if self.closed:
                raise RobotError("TRIAL_CLOSED")
            initial = name == "begin"
            if initial:
                if self.robot or args:
                    raise RobotError("INVALID_BEGIN")
                self.begin()
                name, args = "observe", {"camera": "mast"}
            if not self.robot:
                raise RobotError("BEGIN_REQUIRED")
            if (self.folder / "safety-stop").exists():
                self.close()
                raise RobotError("SAFETY_STOP")
            left = self.task.max_seconds - (time.monotonic() - self.start)
            if left <= 0:
                self.close("budget")
                raise RobotError("TIMEOUT")
            if name == "finish" and set(args) == {"answer"} and isinstance(args["answer"], dict):
                self.state["answer"] = args["answer"]
                self.close("finished")
                return {"submitted": True}
            if self.state["actions"] >= self.task.max_actions:
                raise RobotError("BUDGET: finish uniquement")
            self.state["actions"] += 1
            if isinstance(self.robot.transport, Client):
                self.robot.transport.timeout = min(45, left)
            start = time.monotonic()
            try:
                result = self.robot.call(name, args)
            except (ValueError, RobotError) as exc:
                append(self.folder / "events.jsonl", event="tool_error", name=name, error=str(exc))
                if initial:
                    self.close("observation_error")
                raise
            append(
                self.folder / "events.jsonl",
                event="tool",
                name=name,
                latency=time.monotonic() - start,
            )
            if initial:
                if self.task.scene == SCENE:
                    from .cafe.brief import briefing

                    result.update(
                        reference_image=briefing()["image"], image_order=["reference", "mast"]
                    )
                result.update(
                    mission=self.task.prompt,
                    max_actions=self.task.max_actions,
                    max_seconds=self.task.max_seconds,
                )
            return result | {"actions": self.state["actions"]}
        finally:
            self.lock.release()

    def stop(self) -> Data:
        return self.call("stop", {})
