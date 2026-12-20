"""Private v3 grading. Derive compact evidence without changing the physical verdict."""

import json
import math
from itertools import pairwise
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from robobench.v3.runtime import Rig

type Row = dict[str, Any]
RUBRIC = "v3.1"
EVIDENCE = {"contact_episodes", "extended_episodes", "handling_ok", "wall_pieces"}

# Failed trials with partial credit need explicit observations of possible harm.
HAZARDS = {
    **{
        n: {"damaged", "drops", "protected_shift_m", "forbidden_contacts"}
        for n in (*range(11, 20), 23, 24)
    },
    20: {"stem_contacts", "protected_shift_m", "fallen"},
    21: {"fallen"},
    22: {"fallen"},
    25: {"fragile_loaded", "vial_tilted", "fallen"},
    26: {"violation"},
    27: {"dropped", "plant_hit", "off_target", "torn"},
    28: {"violation"},
    29: {"collapses"},
}


def delivery_ok(r: "Rig") -> bool:
    """Keep the physical delivery evidence even if an earlier touch fails the strict judge."""
    data = r.extra
    ready = data["stable"] >= 2 and not r.contacts and all(h > 0.025 for h in r.lifts.values())
    if r.number == 28:
        return bool(ready and len(data["changes"]) == 2)
    from robobench.v3 import pallet

    y = float(r.d.body("shuttle").xpos[1])
    return bool(
        ready
        and data["shift"] < 0.005
        and data["drift"] < 0.005
        and abs(y - pallet.STROKE) < 0.001
        and all(pallet._inside(r, k, y, pallet.DEPTH) for k in pallet.SECOND)
    )


def _episodes(history: list[Row], total: int) -> tuple[int, int]:
    """Merge increments across sensors and links, using their common 10 Hz clock."""
    last_time = last_hit = -math.inf
    start = 0.0
    count = extended = previous = 0
    previous_forbidden = 0
    for sample in history:
        t = sample["time"]
        current = sample["collisions"]
        forbidden = sample.get("safety", {}).get("forbidden_contacts", 0)
        if (
            not math.isfinite(t)
            or t < last_time
            or type(current) is not int
            or current < previous
            or type(forbidden) is not int
            or forbidden < previous_forbidden
        ):
            raise ValueError("Trace de contacts incohérente")
        if current > previous or forbidden > previous_forbidden:
            if t - last_hit > 0.5 + 1e-8:
                start = t
                count += 1
            if last_hit - start < 1 - 1e-8 <= t - start:
                extended += 1
            last_hit = t
        previous, previous_forbidden, last_time = current, forbidden, t
    if previous + previous_forbidden != total:
        raise ValueError("Compteurs de contact différents du verdict")
    return count, extended


def _handling(n: int, samples: list[Row]) -> Row:
    first, end = samples[0], samples[-1]
    if n in (14, 17):
        return {"handling_ok": end["stowed"] if n == 14 else end["safety"]["ordered"]}
    if n not in (20, 22, 25, 27, 29):
        return {}
    origin = first["objects"]
    if n == 27:
        held = {k for s in samples for k in s["bilateral"]}
        return {
            "ripe_grasps": len({"fruit_a", "fruit_c"} & held),
            "handling_ok": not end["contacts"],
        }
    if n == 20:
        keys = [f"pot{i}" for i in range(4)]
    elif n == 25:
        keys = [k for k in ("bottle", "blue", "case", "vial") if k in origin]
    else:
        keys = list(origin)
    lifted = set()
    for key in keys:
        if n == 20 and all(math.dist(s["objects"][key], origin[key]) <= 0.005 for s in samples):
            lifted.add(key)
            continue
        height = {22: 0.04, 25: 0.035}.get(n, 0.025)
        if not any(
            key in s["bilateral"] and s["objects"][key][2] > origin[key][2] + height
            for s in samples
        ):
            continue
        if n in (22, 25):
            travel = sum(
                math.dist(a["robot"][:2], b["robot"][:2])
                for a, b in pairwise(samples)
                if key in a["bilateral"] and key in b["bilateral"]
            )
            if travel <= 0.30:
                continue
        lifted.add(key)
    evidence: Row = {"handling_ok": bool(keys) and len(lifted) == len(keys) and not end["contacts"]}
    if n == 29:
        # Projected cell counts alone also include pieces lying outside the plane.
        recent = [s for s in samples if s["time"] >= end["time"] - 1]
        evidence["wall_pieces"] = sum(
            abs(x - 0.70) <= 0.16
            and abs(y) <= 0.006
            and z >= 0.28
            and all(
                k not in s["contacts"] and math.dist(s["objects"][k], (x, y, z)) <= 0.005
                for s in recent
            )
            for k, (x, y, z) in end["objects"].items()
            if k in lifted
        )
    return evidence


def evidence(run: Row, history: list[Row]) -> Row:
    m = run["metrics"]
    if (
        run.get("success") is None
        or m.get("human_hit")
        or run.get("status") in ("budget", "abandoned")
        or not history
        or run.get("collisions") is None
    ):
        return {}
    total = run["collisions"] + m.get("forbidden_contacts", 0)
    count, long = _episodes(history, total)
    extra = {"contact_episodes": count, "extended_episodes": long}
    if not run["success"] and "objects" in history[0]:
        extra.update(_handling(run["mission"], history))
    return extra


def measured(folder: Path, run: Row) -> Row:
    """Rebuild from private traces, including pre-grading runs. Never rewrite a trial."""
    path = folder / "truth.jsonl"
    if not path.is_file() or run.get("success") is None:
        return run.get("metrics", {})
    history = [json.loads(line) for line in path.read_bytes().splitlines()]
    return run["metrics"] | evidence(run, history)


def _progress(n: int, m: Row, success: bool) -> float:
    if success:
        return 1.0
    if n == 9:
        return float(m.get("sorted_cubes", 0)) / 3
    if n <= 10:
        return 0.0
    if n <= 19 or n in (23, 24):
        count = m["sorted_objects" if n >= 23 else "sorted_cubes"]
        if not m["released"] or m["drift_m"] > 0.005:
            return 0.0
        ratio = count / (count + m["misplaced"])
        handled = m["held_contact"] and m["lift_m"] >= 0.025
        if n in (14, 17):
            handled = handled and m["handling_ok"]
        if n == 24:
            handled = handled and m["returned"] and m["deposited"]
        return float(ratio if handled else min(0.8, ratio))
    if n in (20, 21, 22, 25) and not m["stable"]:
        return 0.0
    if n == 20:
        if not m["upright"] or max(m["pitch_error_m"], m["offset_error_m"]) > 0.012:
            return 0.0
        return 1.0 if m["handling_ok"] else 0.5
    if n == 21:
        return float(m["loaded"]) / 2 * (1 if m["returned_to_tray"] == 1 else 0.8)
    if n == 22:
        return float(m["correct_places"]) / 2 * (1 if m["handling_ok"] else 0.5)
    if n == 25:
        checks = (
            m["blocker_returned"],
            m["priority_first"],
            m["stock_report_correct"],
            m["compound_picks"] == 2 and not m["early_pivot"],
            m["handling_ok"],
        )
        return float(m["packed"] / m["available"]) * (0.5 + 0.1 * sum(checks))
    if n == 26:
        if not m["loaded"]:
            return 0.0
        if not m["braked"]:
            return 0.4
        if m["first_handled"] < 5 or not m["delivery_ok"]:
            return 0.5 + 0.06 * float(m["first_handled"])
        return 1.0
    if n == 27:
        ripe = min(m["packed"], m["cut"] - m["off_target"], m["ripe_grasps"])
        return float(ripe) / 2 if m["handling_ok"] else 0.0
    if n == 28:
        return (
            float(m["accepted"] + int(m["isolated"]))
            / 6
            * (1 if m["accepted"] < 5 or m["delivery_ok"] else 0.8)
        )
    if n == 29:
        if (
            m["cells"] == 36
            and m["stable_seconds"] >= 5
            and m["max_error_mm"] < 6
            and m["handling_ok"]
        ):
            return 1.0
        return min(0.8, m["cells"] / 36, m["wall_pieces"] / 9)
    raise ValueError("Mission hors protocole")


def grade(n: int, success: bool | None, status: str, collisions: int | None, m: Row) -> Row:
    """No bonus for idle time, a failed submission or a missing measurement."""
    unknown = dict(points=None)
    if n == 24 and m.get("human_hit") is True:
        return dict(points=0.0, human_stop=True)
    if (
        success is None
        or collisions is None
        or (n == 24 and (m.get("invalid") or m.get("human_hit") is not False))
    ):
        return unknown
    if status in ("budget", "abandoned"):
        return dict(points=0.0, submitted=False)
    if status != "finished":
        return unknown
    total = collisions + m.get("forbidden_contacts", 0)
    episodes = m.get("contact_episodes", 0 if not total else None)
    extended = m.get("extended_episodes", 0 if not total else None)
    if episodes is None or extended is None:
        return unknown
    if (
        type(episodes) is not int
        or type(extended) is not int
        or not 0 <= extended <= episodes <= total
        or bool(episodes) != bool(total)
    ):
        raise ValueError("Nombre d’épisodes incompatible avec les contacts")
    try:
        fraction = _progress(n, m, success)
    except (KeyError, ZeroDivisionError):
        return unknown
    if not 0 <= fraction <= 1:
        raise ValueError("Avancement hors limites")
    if fraction and (not success or n == 29) and HAZARDS.get(n, set()) - m.keys():
        return unknown
    contact = min(20, 2 * episodes + 3 * extended)
    losses = (
        m.get("drops", 0) + m.get("collapses", 0) + int(bool(m.get("dropped") or m.get("fallen")))
    )
    incident = min(30, 10 * losses)
    serious = m.get("damaged", 0) + m.get("torn", 0) + m.get("off_target", 0)
    serious += sum(
        bool(m.get(key)) for key in ("plant_hit", "violation", "fragile_loaded", "vial_tilted")
    )
    serious += int(m.get("protected_shift_m", 0) > 0.005) + int(m.get("stem_contacts", 0) > 0)
    damage = min(75, 25 * serious)
    if min(incident, damage) < 0:
        raise ValueError("Pénalité négative")
    if not success and fraction == 1 and not (contact or incident or damage):
        # A strict failure with no recorded cause cannot certify full credit.
        return unknown
    points = fraction * max(0, 100 - contact - incident - damage)
    return dict(
        points=round(points, 6),
        completion=round(fraction, 6),
        contact_penalty=contact,
        incident_penalty=incident,
        major_penalty=damage,
        episodes=episodes,
        extended=extended,
    )
