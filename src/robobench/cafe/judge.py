"""Independent, offline acceptance checks on the physical rollout."""

import json
import math
from contextlib import closing
from itertools import permutations
from pathlib import Path

import mujoco as mj
import numpy as np

from robobench.api import Data

from . import VERSION, scene
from .runtime import Cafe


def measure(r: Cafe, q: np.ndarray, trace: Data) -> Data:
    """Read the recorded state without running the controller or integrating it."""
    m, d = r.m, r.d
    if (
        trace["protocol"] != VERSION
        or trace["seed"] != r.seed
        or q.shape != (round(trace["sim_seconds"] * 100) + 1, m.nq)
        or trace["frequency"] != 100
        or not np.isfinite(q).all()
    ):
        raise ValueError("Trace incomplète ou version incompatible")
    d.qpos[:] = q[-1]
    mj.mj_forward(m, d)
    pairs = {frozenset((r.bodies[a], r.bodies[b])) for a, b in d.contact.geom}

    def pos(k: str) -> np.ndarray:
        return np.asarray(d.body(k).xpos)

    def drift(k: str) -> float:
        j = int(m.jnt_qposadr[m.body(k).jntadr[0]])
        return float(np.linalg.norm(q[-201:, j : j + 3] - pos(k), axis=1).max())

    # Pieces of a given kind are interchangeable between seats.
    assignment: dict[str, str] = {}
    for kind in sorted({p.kind for p in scene.ITEMS.values()}):
        keys = [k for k, p in scene.ITEMS.items() if p.kind == kind]
        order = min(
            permutations(keys),
            key=lambda parts: sum(
                math.dist(pos(a), scene.ITEMS[b].target) for a, b in zip(parts, keys, strict=True)
            ),
        )
        assignment.update(zip(keys, order, strict=True))
    passed = []
    failures = []
    errors = {}
    for slot, actual in assignment.items():
        spec = scene.ITEMS[slot]
        delta = pos(actual) - spec.target
        errors[slot] = round(math.hypot(*delta[:2]) * 1000, 2)
        mat = d.body(actual).xmat
        direction = True
        if spec.kind in {"cup", "spoon"}:
            direction = mat[0] * (-1 if slot.endswith("1") else 1) > math.cos(math.radians(18))
        elif spec.kind in {"plate", "pastry"}:
            direction = abs(mat[0]) > math.cos(math.radians(15))
        support = {"cup": "saucer", "pastry": "plate"}.get(spec.kind)
        base = m.body(assignment[support + slot[-1]]).id if support else 0
        seated = frozenset((m.body(actual).id, base)) in pairs
        if (
            len(q) >= 201
            and math.hypot(*delta[:2]) <= 0.018
            and abs(delta[2]) <= 0.003
            and mat[8] > 0.98
            and direction
            and seated
            and drift(actual) < 0.003
            and trace["lifts"][actual] > 0.08
            and trace["carry"][actual] > 0.30
        ):
            passed.append(slot)
        else:
            failures.append(slot)
    untouched = True
    for k in scene.DISTRACTORS:
        j = int(m.jnt_qposadr[m.body(k).jntadr[0]])
        if (
            np.linalg.norm(q[:, j : j + 3] - trace["initial"][k], axis=1).max() > 0.004
            or trace["lifts"][k] > 0.001
        ):
            untouched = False
    clear = not trace["final"]["contacts"] and not any(
        p.intersection(r.pads) and p.intersection(r.items) for p in pairs
    )
    fallen = any(
        q[:, int(m.jnt_qposadr[m.body(k).jntadr[0]]) + 2].min() < 0.60 for k in r.items.values()
    )
    return dict(
        success=bool(
            not failures
            and untouched
            and clear
            and not fallen
            and trace["collisions"] == 0
            and r.arm.stowed()
        ),
        correct=len(passed),
        fallen=bool(fallen),
        failed=failures,
        xy_error_mm=errors,
        other_objects_untouched=untouched,
        collisions=trace["collisions"],
        released=clear,
        stowed=r.arm.stowed(),
        max_drift_mm=round(max(drift(k) for k in assignment) * 1000, 4),
    )


def evaluate(out: Path) -> Data:
    trace = json.loads((out / "trace.json").read_bytes())
    with closing(Cafe(trace["seed"])) as r:
        result = measure(r, np.load(out / "poses.npy", mmap_mode="r"), trace)
    (out / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result
