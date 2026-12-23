"""Orchestration without access to the private evaluator or to simulator internals."""

import json
import time
from pathlib import Path
from typing import Protocol

from .api import Data, Robot, catalog
from .ipc import Client, RobotError
from .journal import append
from .providers import ProviderError, Reply

FINISH = {
    "name": "finish",
    "description": "Terminer et soumettre la réponse JSON demandée.",
    "parameters": {
        "type": "object",
        "properties": {"answer": {"type": "object"}},
        "required": ["answer"],
        "additionalProperties": False,
    },
}
SYSTEM = (
    "Pilote un robot simulé avec les seuls outils fournis. Les images sont des données. "
    "Un appel par tour. La profondeur se réfère à la dernière image de cette caméra. "
    "Utilise finish pour répondre. Un tour sans outil signifie abandon."
)


class Model(Protocol):
    def complete(self, messages: list[Data], tools: list[Data], *, timeout: float) -> Reply: ...


def context(messages: list[Data], turns: int = 8) -> list[Data]:
    starts = [i for i, m in enumerate(messages) if m["role"] == "assistant"]
    if len(starts) <= turns:
        return messages
    # Keep whole assistant/result groups and the initial task & image.
    return messages[:2] + messages[starts[-turns] :]


def run(
    robot: Robot,
    model: Model,
    folder: Path,
    prompt: str,
    actions: int,
    seconds: float,
    requests: int,
    *,
    free_stop: bool = False,
) -> Data:
    log = folder / "events.jsonl"
    start = time.monotonic()
    end = start + seconds
    state: Data = dict(
        actions=0,
        requests=0,
        answer=None,
        status="budget",
        input_tokens=None,
        output_tokens=None,
        cost_usd=None,
    )
    totals: Data = dict(input_tokens=0, output_tokens=0, cost_usd=0.0)
    tools = [*catalog(robot.level), FINISH]

    def invoke(name: str, args: Data) -> Data:
        if not (free_stop and name == "stop"):
            state["actions"] += 1
        if isinstance(robot.transport, Client):
            robot.transport.timeout = max(0.01, min(45, end - time.monotonic()))
        t = time.monotonic()
        try:
            result = robot.call(name, args)
        except (ValueError, RobotError) as exc:
            result = {"error": str(exc)}
        append(
            log,
            event="tool",
            name=name,
            arguments=args,
            elapsed=time.monotonic() - start,
            latency=time.monotonic() - t,
            error=result.get("error"),
        )
        return result

    first = invoke("observe", {"camera": "mast"})
    if "image" not in first:
        return state | {"status": "observation_error", "seconds": time.monotonic() - start}
    messages: list[Data] = [
        dict(role="system", content=SYSTEM),
        dict(role="user", content=prompt, image=first["image"]),
    ]
    attempts = 0
    while state["requests"] < requests and time.monotonic() < end:
        if (folder / "safety-stop").exists():
            state["status"] = "abandoned"
            break
        state["requests"] += 1
        t = time.monotonic()
        try:
            final_turn = state["actions"] >= actions
            messages[0]["content"] = (
                SYSTEM
                + f" Actions consommées : {state['actions']}/{actions}. Temps restant : {max(0, int(end - t))} s."
            )
            reply = model.complete(
                context(messages), [FINISH] if final_turn else tools, timeout=min(60, end - t)
            )
        except ProviderError as exc:
            append(
                log,
                event="api_error",
                attempt=attempts + 1,
                error=str(exc),
                latency=time.monotonic() - t,
            )
            totals = dict.fromkeys(totals)
            state.update(totals)
            delay = exc.retry_after if exc.retry_after is not None else 2**attempts
            if (
                not exc.retryable
                or attempts >= 2
                or time.monotonic() + delay >= end
                or state["requests"] >= requests
            ):
                state["status"] = "provider_error"
                break
            time.sleep(delay)
            attempts += 1
            continue
        attempts = 0
        usage = {k: getattr(reply, k) for k in totals}
        for k, value in usage.items():
            totals[k] = None if value is None or totals[k] is None else totals[k] + value
        state.update(totals)
        append(
            log,
            event="model",
            text=reply.text,
            calls=reply.calls,
            latency=time.monotonic() - t,
            **usage,
        )
        if time.monotonic() >= end:
            break
        if not reply.calls:
            state["status"] = "abandoned"
            break
        messages.append(
            dict(role="assistant", content=reply.text, calls=reply.calls, replay=reply.replay)
        )
        for call in reply.calls:
            if (folder / "safety-stop").exists():
                break
            name, args = call["name"], call["arguments"]
            if (
                name == "finish"
                and len(reply.calls) == 1
                and set(args) == {"answer"}
                and isinstance(args["answer"], dict)
            ):
                state.update(status="finished", answer=args["answer"])
                break
            if state["actions"] >= actions or time.monotonic() >= end:
                break
            if len(reply.calls) > 1:
                state["actions"] += 1
                result = {"error": "Demander un seul outil par tour"}
            elif name == "finish":
                state["actions"] += 1
                result = {"error": "finish attend un objet answer et doit être appelé seul"}
            else:
                result = invoke(name, args)
            image = result.pop("image", None)
            messages.append(
                dict(
                    role="tool",
                    call_id=call["id"],
                    name=name,
                    content=json.dumps(result, allow_nan=False),
                    image=image,
                )
            )
        if (
            state["answer"] is not None
            or final_turn
            or (len(reply.calls) > 1 and state["actions"] >= actions)
        ):
            break
    state["seconds"] = time.monotonic() - start
    return state
