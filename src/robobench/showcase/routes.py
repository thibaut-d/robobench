"""Operator-only routes using the tested motor sequences in this checkout."""

import math
import runpy
from functools import lru_cache
from typing import Any

from robobench.api import Data, Robot
from robobench.mj.tidy import destinations
from robobench.scenes import palette
from robobench.science import evaluate
from robobench.v3.bedroom import Bedroom
from robobench.v42 import early
from robobench.v42.evidence import observation, stable_buffer
from robobench.v43.catalog import CATALOG


@lru_cache
def fixture(n: int) -> Data:
    name = "mj_tasks" if n < 11 else "constrained" if n <= 17 else "tidy"
    return runpy.run_path(f"tests/test_{name}.py")


def setup(n: int) -> Any:
    factory = Bedroom if n == 23 else fixture(n)["Traced" if n < 11 else "Fixture"]
    r: Any = factory(CATALOG[n].scene, 42, True)
    r.samples = r.history = [r.snapshot()]
    return r


def run(r: Any, n: int, events: list[Any]) -> Data:
    bot = Robot(r)
    answer: Data = {}
    views = []
    before = None

    def see() -> None:
        bot.observe("mast")
        if n in (3, 10):
            views.append(observation(r, "mast", before))

    if n in (1, 2, 3, 4, 5, 10):
        see()
        r.settle()
    if n in (1, 2, 3):
        if n == 3:
            bot.move_forward(0.74)
            see()
            bot.move_backward(0.74)
        for _ in range(4 if n == 1 else 2):
            bot.rotate(math.pi / 2)
            see()
            r.settle()
        if n == 3:
            bot.move_forward(0.74)
            see()
            answer = dict(cubes=3, boites=1, bouteilles=1, tasses=1)
        elif n == 1:
            answer = dict(tables=2, chaises=2, etageres=1)
        else:
            answer = dict(rouges=sum(v == "red" for v in palette(42).values()))
    if n == 4:
        bot.move_forward(0.65)
        r.settle()
    if n in (5, 10):
        if n == 10:
            bot.move_forward(0.68)
            see()
            while len(events) < 30:
                for _ in range(10):
                    r.step()
                bot.get_robot_state()
            before = r.snapshot()["objects"]["red1"]
            r.disturb()
            r.settle()
            see()
        else:
            bot.observe("wrist")
        x, y, z = r.snapshot()["objects"]["red1"]
        u, v, t = r.snapshot()["robot"]
        answer = dict(
            xyz=[
                (x - u) * math.cos(t) + (y - v) * math.sin(t),
                (y - v) * math.cos(t) - (x - u) * math.sin(t),
                z,
            ]
        )
        r.settle()
    if n == 6:
        r.pick("red1")
        r.check(6)
    if n == 7:
        x, y, z = r.snapshot()["objects"]["green1"]
        for i, k in enumerate(("red1", "blue1")):
            r.pick(k)
            r.place(x, y, z + 0.05 * (i + 1))
        r.check(7)
    if n in (8, 9):
        fixture(n)["test_carry" if n == 8 else "test_sort"](r)
    if 11 <= n <= 17:
        fixture(n)["run"](r, n, 0.0)
    if n in (18, 19, 23):
        if n == 23:
            r.tidy(42)
        else:
            for k in ["red1"] if n == 18 else ["blue1", "red1", "green1"]:
                r.sort(k, destinations(n, 42)[k])
        for _ in range(215):
            r.step()
    truth = dict(
        r.snapshot(),
        history=r.samples,
        colors=palette(42),
        moved=n == 10,
        before_disturbance=before,
        views=views,
    )
    if n <= 10:
        return early.evaluate(n, answer, truth)
    if n == 17 and not stable_buffer(r.history):
        raise ValueError("Dépose instable")
    return evaluate(20 if n == 23 else n, answer, truth)
