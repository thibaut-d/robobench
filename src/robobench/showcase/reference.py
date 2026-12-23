"""Private v4.3 reference captures at 100 Hz. Run from a development checkout."""

import argparse
from contextlib import closing
from pathlib import Path
from typing import Any

import numpy as np

from robobench.cafe import scene
from robobench.cafe.runtime import Cafe
from robobench.v3.__main__ import dump
from robobench.v43 import visitor
from robobench.v43.catalog import details

OUT = Path("reports/ref43-web")


def record(n: int) -> None:
    OUT.mkdir(exist_ok=True, parents=True)
    file = OUT / f"{n}.json"
    if file.exists():
        raise FileExistsError(file)
    task, meta = details(n, 42, "mujoco", "v4.3")
    if n in (24, 27, 29):
        r: Any = visitor.Rig(n, 42)
    elif n == 22:
        r = Cafe(42)
    else:
        from .routes import setup

        r = setup(n)
    with closing(r):
        q = [r.d.qpos.copy()]
        events: list[Any] = []
        step, call = r.step, r.call

        def sample() -> None:
            step()
            q.append(r.d.qpos.copy())

        def act(name: str, args: dict[str, Any]) -> Any:
            index = len(q) - 1
            resp = call(name, args)
            events.append([index, len(q) - 1, name, args, r.snapshot()["bilateral"]])
            return resp

        r.step = sample
        r.call = act
        if n == 22:
            r.service(list(scene.ITEMS))
            result = r.verdict()
        elif n in (24, 27, 29):
            if n == 24:
                visitor.reference(r)
            else:
                r.task.reference(r)
            r.wait(5.15 if n == 29 else 2.15)
            result = r.verdict()
        else:
            from .routes import run

            result = run(r, n, events)
        print(n, len(q), len(events), result["success"], r.collisions, flush=True)
        if not result["success"]:
            raise ValueError(result)
        if n in (22, 24, 27, 29):
            assert len(q) == r.frames + 1
        data = dict(
            mission=n,
            seed=42,
            controller="reference",
            engine="mujoco",
            **meta,
            prompt=task.prompt,
            success=True,
            verdict=result,
            collisions=r.collisions,
            events=events,
            actions=len(events),
            frequency=100,
            sim_seconds=(len(q) - 1) / 100,
        )
        if n == 22:
            data.update(stages=r.stages, initial=r.initial)
        np.savez(OUT / f"{n}.npz", q=np.asarray(q))
        file.write_text(dump(data), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("numbers", type=int, nargs="+")
    for number in parser.parse_args().numbers:
        print("start", number, flush=True)
        record(number)
