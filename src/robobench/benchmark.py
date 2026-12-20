"""Trusted supervisor. Each run owns a new simulator and a private trace."""

import json
import time
from dataclasses import asdict
from pathlib import Path

from . import agent
from .api import Data, Level, catalog
from .journal import save
from .launch import EngineName, directory, hardware, session
from .protocol32 import SCENE, details
from .providers import Provider
from .science import evaluate
from .v3.catalog import MODULES


def score(folder: Path, state: Data) -> Data:
    history = [
        json.loads(line)
        for line in (folder / "truth.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    outcome = _verdict(folder, state, history)
    if state.get("protocol") in ("v3", "v3.2"):
        from .science import grading32
        from .science.grading import RUBRIC, evidence, grade

        run = state | outcome
        metrics = outcome["metrics"]
        modern = state["protocol"] == "v3.2"
        metrics.update((grading32.evidence if modern else evidence)(run, history))
        outcome["grading"] = dict(
            rubric=grading32.RUBRIC if modern else RUBRIC,
            **(grading32.grade if modern else grade)(
                run["mission"], run["success"], run["status"], run["collisions"], metrics
            ),
        )
    return outcome


def _verdict(folder: Path, state: Data, history: list[Data]) -> Data:
    truth = history[-1]
    result: Data = {
        "sim_seconds": truth["time"] - history[0]["time"],
        "collisions": truth["collisions"],
    }
    n = state["mission"]
    if state.get("protocol") in ("v3", "v3.2"):
        if n in MODULES:
            data = json.loads((folder / "verdict.json").read_text(encoding="utf-8"))
            if any(state[key] != data[key] for key in ("seed", "mission", "scene_sha256")):
                raise ValueError("Verdict v3 incompatible")
            metrics = data["verdict"]
            ok = metrics.pop("success")
            if metrics.get("human_hit"):
                return result | dict(
                    success=False, status="abandoned", metrics=metrics, reason="Contact humain"
                )
            if metrics.get("invalid"):
                return result | dict(
                    success=None, metrics=metrics, reason="Perturbation incomplète"
                )
            reason = "Objectif atteint" if ok else "Critères non satisfaits"
            if state["answer"] is None:
                ok = False if state["status"] in ("abandoned", "budget") else None
                reason = state["status"]
            return result | dict(success=ok, metrics=metrics, reason=reason)
        if n == 23:
            n = 20
    if n >= 11:
        if truth.get("safety", {}).get("seed") != state["seed"]:
            return result | dict(success=None, metrics={}, reason="Variante de scène incohérente")
        verdict = evaluate(n, state["answer"] or {}, {**truth, "history": history[:-1]})
        if state["answer"] is None:
            verdict["success"] = False if state["status"] in ("abandoned", "budget") else None
            verdict["reason"] = state["status"]
        return result | verdict
    if state["answer"] is None:
        failed = state["status"] in ("abandoned", "budget")
        return result | dict(success=False if failed else None, metrics={}, reason=state["status"])
    return result | evaluate(state["mission"], state["answer"], {**truth, "history": history[:-1]})


def experiment(
    root: Path | None,
    runs: Path,
    model: Provider,
    mission: int,
    seed: int,
    level: Level,
    requests: int | None,
    allow_remote: bool = False,
    engine: EngineName = "mujoco",
    version: str = "v2",
) -> Path:
    if not model.settings["local"] and (not allow_remote or requests is None):
        raise ValueError("Profil externe : --allow-remote et --max-requests requis")
    task, scene_details = details(mission, seed, engine, version)
    limit = requests if requests is not None else task.max_actions + 1
    if limit <= 0:
        raise ValueError("Budget de requêtes invalide")
    folder = directory(runs)
    cfg = dict(
        **hardware(engine),
        **scene_details,
        experiment=True,
        scene=task.scene,
        seed=seed,
        headless=True,
        port=0,
        level=level,
        max_seconds=task.max_seconds,
        disturb_at=task.max_actions // 2 if mission == 10 else None,
    )
    save(
        folder / "config.json",
        dict(
            simulator=cfg,
            task=asdict(task),
            settings=model.settings,
            tools=[*catalog(level), agent.FINISH],
            system=agent.SYSTEM,
            max_requests=limit,
        ),
    )
    state: Data = dict(
        **hardware(engine),
        **scene_details,
        model=model.settings["model"],
        provider=model.settings["provider"],
        agent="generic",
        max_requests=limit,
        mission=mission,
        seed=seed,
        level=level,
        actions=None,
        input_tokens=None,
        output_tokens=None,
        cost_usd=None,
        collisions=None,
        sim_seconds=None,
        success=None,
        metrics={},
        seconds=None,
    )
    start = time.monotonic()
    try:
        with session(root, folder, cfg) as robot:
            active: agent.Model = model
            if task.scene == SCENE:
                from .cafe.brief import PhotoModel

                active = PhotoModel(model)
            state.update(
                agent.run(
                    robot, active, folder, task.prompt, task.max_actions, task.max_seconds, limit
                )
            )
            if task.scene == "v3-25" and state.get("answer") is not None:
                save(folder / "answer.json", state["answer"])
        state.update(score(folder, state))
    except Exception as exc:
        state["reason"] = f"Expérience interrompue ({type(exc).__name__})"
        raise
    finally:
        state["wall_seconds"] = time.monotonic() - start
        save(folder / "result.json", state)
    return folder
