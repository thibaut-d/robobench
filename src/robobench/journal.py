"""Local files only. The evaluator's stream never crosses the tool boundary."""

import base64
import json
from pathlib import Path
from typing import Any


def save(path: Path, data: Any) -> None:
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2)
    temp = path.with_suffix(".tmp")
    temp.write_text(payload, encoding="utf-8")
    temp.replace(path)


def append(path: Path, **data: Any) -> None:
    with path.open("a", encoding="utf-8") as file:
        print(json.dumps(data, ensure_ascii=False, allow_nan=False), file=file)


def record(
    folder: Path,
    index: int,
    name: str,
    args: dict[str, Any],
    result: dict[str, Any],
    sim_time: float,
) -> None:
    payload = result.copy()
    if "image" in payload:
        filename = f"frame-{index:05}.png"
        (folder / filename).write_bytes(base64.b64decode(payload["image"], validate=True))
        payload["image"] = filename
    append(
        folder / "tools.jsonl",
        index=index,
        sim_time=sim_time,
        name=name,
        arguments=args,
        result=payload,
    )
