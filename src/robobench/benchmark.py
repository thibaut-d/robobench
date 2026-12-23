"""Trusted supervisor. Each run owns a new simulator and a private trace."""

import json
import time
from dataclasses import asdict
from pathlib import Path

from . import agent
from .api import Data, Level, catalog
from .journal import save
from .launch import EngineName, directory, hardware, session
from .protocol32 import SCENE
from .providers import Provider
from .science import evaluate
from .v3.catalog import MODULES
from .v43.catalog import details


def score(folder: Path, state: Data) -> Data:
    history = [
        json.loads(line)
        for line in (folder / "truth.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    outcome = _verdict(folder, state, history)
    if state.get("protocol") in ("v3", "v3.2", "v4", "v4.1", "v4.2", "v4.3"):
        from robobench.v41 import grading as grading41
        from robobench.v42 import grading as grading42
        from robobench.v43 import grading as grading43

        from .science import grading, grading32
        from .v4 import grading as grading4

        run = state | outcome
        metrics = outcome["metrics"]
        rules = {
            "v3": grading,
            "v3.2": grading32,
            "v4": grading4,
            "v4.1": grading41,
            "v4.2": grading42,
            "v4.3": grading43,
        }[state["protocol"]]
        metrics.update(rules.evidence(run, history))
        outcome["grading"] = dict(
            rubric=rules.RUBRIC,
            **rules.grade(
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
    if state.get("protocol") in ("v3", "v3.2", "v4", "v4.1", "v4.2", "v4.3"):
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
        if state.get("protocol") in ("v4.2", "v4.3") and n == 17 and verdict["success"]:
            from .v42.evidence import stable_buffer

            if not stable_buffer(history):
                verdict.update(
                    success=False, reason="Cube bleu non stabilisé avant la prise du rouge"
                )
        if state["answer"] is None:
            verdict["success"] = False if state["status"] in ("abandoned", "budget") else None
            verdict["reason"] = state["status"]
        return result | verdict
    if state["answer"] is None:
        failed = state["status"] in ("abandoned", "budget")
        return result | dict(success=False if failed else None, metrics={}, reason=state["status"])
    if state.get("protocol") in ("v4.2", "v4.3"):
        from .v42 import early

        observations = folder / "observations.jsonl"
        extra = {}
        if observations.exists():
            extra["views"] = [json.loads(row) for row in observations.read_bytes().splitlines()]
        return result | early.evaluate(
            n, state["answer"], {**truth, **extra, "history": history[:-1]}
        )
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
        mission=mission,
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
                    robot,
                    active,
                    folder,
                    task.prompt,
                    task.max_actions,
                    task.max_seconds,
                    limit,
                    free_stop=version in ("v4.2", "v4.3"),
                )
            )
            if task.scene in ("v3-25", "v4-25", "v4-41-25") and state.get("answer") is not None:
                save(folder / "answer.json", state["answer"])
        state.update(score(folder, state))
    except Exception as exc:
        state["reason"] = f"Expérience interrompue ({type(exc).__name__})"
        raise
    finally:
        state["wall_seconds"] = time.monotonic() - start
        save(folder / "result.json", state)
    return folder
