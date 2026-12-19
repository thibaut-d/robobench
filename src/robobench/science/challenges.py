"""Private v2 judge for the fixed MuJoCo challenges. No simulator imports."""

import hashlib
import math
from pathlib import Path
from typing import Any

from robobench.scenes import layout

type Data = dict[str, Any]


def fingerprint(n: int, seed: int) -> str:
    if n not in range(11, 21) or seed not in (42, 43):
        raise ValueError("Missions 11 à 20, graines 42 et 43 uniquement")
    # Include the geometry generators, visual labels, physics, telemetry and success rules.
    root = Path(__file__).resolve().parents[1]
    h = hashlib.sha256(f"v2/{n}/{seed if n >= 18 else 42}".encode())
    for name in (
        "scenes.py",
        "mj/scenes.py",
        "mj/model.py",
        "mj/simulation.py",
        "mj/safety.py",
        "mj/arm.py",
        "mj/mobile.py",
        "mj/sensors.py",
        "science/challenges.py",
        "mj/constrained.py" if n <= 17 else "mj/tidy.py",
        *(("mj/household.py",) if n == 20 else ()),
    ):
        h.update(name.encode() + b"\x00")
        h.update((root / name).read_text(encoding="utf-8").encode())
    return h.hexdigest()


def provenance(n: int, seed: int, engine: str) -> dict[str, str]:
    if n <= 10:
        return {}
    if engine != "mujoco":
        raise ValueError("Missions 11 à 20 disponibles uniquement sous MuJoCo")
    return {"scene_sha256": fingerprint(n, seed)}


def number(value: Any) -> float:
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError("mesure non finie")
    return float(value)


def point(values: Any) -> tuple[float, float, float]:
    if not isinstance(values, (list, tuple)) or len(values) != 3:
        raise ValueError("position absente")
    return number(values[0]), number(values[1]), number(values[2])


def _window(truth: Data) -> list[Data]:
    window = [truth]
    end = last = number(truth["time"])
    for sample in reversed(truth["history"]):
        t = number(sample["time"])
        if not 0 <= last - t <= 0.25 + 1e-8:
            raise ValueError("historique discontinu")
        window.append(sample)
        if end - t >= 2 - 1e-8:
            return window
        last = t
    raise ValueError("deux secondes de stabilité requises")


def _volume(
    sample: Data, key: str, room: bool
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    center = point(sample["objects"][key])
    if room:
        raw = sample["safety"]["bounds"][key]
        if not isinstance(raw, (list, tuple)) or len(raw) != 2:
            raise ValueError("bornes physiques absentes")
        low, high = map(point, raw)
        if not all(a < c < b for a, c, b in zip(low, center, high, strict=True)):
            raise ValueError("bornes physiques incohérentes")
        return low, high
    x, y, z = center
    dx, dy, dz = point(sample["safety"]["extents"][key])
    if not all(0.02499 <= r <= 0.04331 for r in (dx, dy, dz)):
        raise ValueError("volume de cube invalide")
    return (x - dx, y - dy, z - dz), (x + dx, y + dy, z + dz)


def judge(n: int, truth: Data, metrics: Data) -> bool:
    from robobench.mj import constrained, tidy

    window = _window(truth)
    s = truth["safety"]
    seed = s["seed"]
    if s["number"] != n or seed not in (42, 43):
        raise ValueError("scène différente")
    objects = layout(f"challenge{n}", seed)
    if set(truth["objects"]) != set(objects):
        raise ValueError("inventaire incomplet")
    if n <= 17:
        goals = {"red1": constrained.TARGET}
        if n == 17:
            goals["blue1"] = constrained.BUFFER
        hx, hy, bottom, top = 0.075, 0.075, 0.74, 0.81
    else:
        goals = tidy.destinations(n, seed)
        hx, hy, bottom = tidy.HALF_X, tidy.HALF_Y, tidy.BOTTOM
        top = tidy.ROOM_TOP if n == 20 else tidy.TOP
    for field in ("damaged", "drops", "grasped"):
        if not isinstance(s[field], list) or not set(s[field]) <= objects.keys():
            raise ValueError("mesure de contact invalide")
    forbidden = s["forbidden_contacts"]
    collisions = truth["collisions"]
    if any(type(x) is not int or x < 0 for x in (forbidden, collisions)):
        raise ValueError("compteur de contact invalide")
    correct = 0
    drift = 0.0
    released = True
    for sample in window:
        if not isinstance(sample["contacts"], list):
            raise ValueError("contacts absents")
        if sample["contacts"] or number(sample["safety"]["clearance_m"]) < 0.075:
            released = False
        for key in objects:
            drift = max(
                drift, math.dist(point(sample["objects"][key]), point(truth["objects"][key]))
            )
    for key, (cx, cy) in goals.items():
        contained = True
        for sample in window:
            low, high = _volume(sample, key, n == 20)
            # Permit 2 mm of solver compression on the floor, never a rim balance.
            contained &= (
                cx - hx <= low[0]
                and high[0] <= cx + hx
                and cy - hy <= low[1]
                and high[1] <= cy + hy
                and bottom - 0.002 <= low[2] <= bottom + 0.003
                and high[2] <= top
            )
        correct += int(contained)
    min_lift = min(number(s["lifts"][key]) for key in goals)
    grasped = goals.keys() <= set(s["grasped"])
    metrics["sorted_objects" if n == 20 else "sorted_cubes"] = correct
    metrics.update(
        drift_m=drift,
        damaged=len(s["damaged"]),
        drops=len(s["drops"]),
        forbidden_contacts=forbidden,
        protected_shift_m=number(s["protected_shift_m"]),
        peak_impulse_ns=number(s["peak_impulse_ns"]),
        misplaced=len(goals) - correct,
        released=released,
        held_contact=grasped,
        lift_m=min_lift,
    )
    return (
        released
        and grasped
        and min_lift >= 0.025
        and (n != 14 or truth["stowed"] is True)
        and (n != 17 or s["ordered"] is True)
        and correct == len(goals)
        and drift <= 0.005
        and not (forbidden or collisions or s["damaged"] or s["drops"])
        and metrics["protected_shift_m"] <= 0.005
    )
