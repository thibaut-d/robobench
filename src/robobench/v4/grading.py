"""Rubric for v4. Keep v3.2 scoring intact for the other 24 tasks."""

from __future__ import annotations

import json
import math
from pathlib import Path
from statistics import fmean
from typing import TYPE_CHECKING

from robobench.api import Data
from robobench.science import grading32

from .catalog import CATALOG, MODULES

if TYPE_CHECKING:
    from robobench.science.archive import Archive

RUBRIC = "v4"
COUNTS = {
    20: ("planted", 4),
    21: ("delivered", 4),
    25: ("packed", 7),
    26: ("first_handled", 4),
    28: ("accepted", 5),
}
FLAGS = {
    20: {"stable"},
    21: {"long_stock_preserved", "fault", "fallen"},
    25: {"upright", "stable", "priority_first", "stock_report_correct", "fragile_loaded", "fallen"},
    26: {"loaded", "braked", "violation", "fallen", "fragile_loaded"},
    28: {"isolated", "violation"},
}
FIELDS = {
    20: {"damaged_stems"},
    21: {"cycles", "extracted", "axial_error_mm"},
    25: {"misplaced"},
    26: {"distance_m", "peak_speed_m_s", "remaining_shift_m", "transport_drift_m", "regrasps"},
    28: {"stable_seconds"},
}


def allowed(n: int) -> set[str]:
    return FLAGS[n] | FIELDS[n] | {COUNTS[n][0], "contact_episodes", "extended_episodes"}


def evidence(run: Data, history: list[Data]) -> Data:
    if run["mission"] in MODULES:
        history = [dict(time=h["time"], collisions=h["collisions"]) for h in history]
    return grading32.evidence(run, history)


def measured(folder: Path, run: Data) -> Data:
    if run["mission"] not in MODULES:
        return grading32.measured(folder, run)
    m = dict(run.get("metrics", {}))
    file = folder / "truth.jsonl"
    if file.exists() and run["success"] is not None:
        m.update(evidence(run, [json.loads(row) for row in file.read_bytes().splitlines()]))
    return m


def grade(n: int, success: bool | None, status: str, collisions: int | None, m: Data) -> Data:
    if n not in MODULES or status != "finished" or success is None or collisions is None:
        return grading32.grade(n, success, status, collisions, m)
    key, goal = COUNTS[n]
    required = FLAGS[n] | {key} | (FIELDS[n] - {"axial_error_mm"})
    if not required <= m.keys():
        return dict(points=None)
    if (
        type(m[key]) is not int
        or not 0 <= m[key] <= goal
        or any(type(m[f]) is not bool for f in FLAGS[n])
    ):
        raise ValueError("Mesures physiques v4 invalides")
    episodes = m.get("contact_episodes", 0 if not collisions else None)
    long = m.get("extended_episodes", 0 if not collisions else None)
    if episodes is None or long is None:
        return dict(points=None)
    if (
        type(episodes) is not int
        or type(long) is not int
        or not 0 <= long <= episodes <= collisions
        or bool(episodes) != bool(collisions)
    ):
        raise ValueError("Épisodes incohérents")
    for name in FIELDS[n].intersection(
        {"damaged_stems", "misplaced", "cycles", "extracted", "regrasps"}
    ):
        if name in m and (type(m[name]) is not int or m[name] < 0):
            raise ValueError("Compteur v4 invalide")
    for name in FIELDS[n]:
        value = m.get(name)
        if name == "axial_error_mm" and value is None and not m["cycles"]:
            continue
        if value is None:
            return dict(points=None)
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError("Mesure v4 invalide")
    if success and (
        (n == 21 and (m["cycles"] != 3 or m["extracted"] != 4))
        or (n == 28 and m["stable_seconds"] < 2)
        or (
            n == 26
            and (
                m["distance_m"] <= 4.4
                or m["peak_speed_m_s"] <= 0.4
                or m["remaining_shift_m"] >= 0.006
                or m["transport_drift_m"] >= 0.01
                or m["regrasps"]
            )
        )
    ):
        raise ValueError("Preuve physique v4 incohérente")
    bad = any(
        m.get(k) for k in ("fault", "violation", "fragile_loaded", "damaged_stems", "misplaced")
    )
    bad = bad or any(m.get(k) is False for k in ("upright", "long_stock_preserved"))
    progress = m[key] / goal
    if n == 25:
        progress = (m[key] + int(m["priority_first"]) + int(m["stock_report_correct"])) / 9
    elif n == 26:
        progress = (2 * int(m["loaded"]) + 2 * int(m["braked"]) + m[key]) / 8
    elif n == 28:
        progress = (m[key] + int(m["isolated"])) / 6
    if success and (
        progress != 1 or bad or collisions or m.get("fallen") or m.get("stable") is False
    ):
        raise ValueError("Succès v4 incompatible avec les mesures")
    if not success:
        progress = min(progress, 0.95)
    penalty = min(20, 2 * episodes + 3 * long)
    incident = 10 * int(m.get("fallen", False))
    major = 25 * int(bad)
    return dict(
        points=round(progress * (100 - penalty - incident - major), 6),
        completion=round(progress, 6),
        contact_penalty=penalty,
        incident_penalty=incident,
        major_penalty=major,
        episodes=episodes,
        extended=long,
    )


def scores(a: Archive) -> Data:
    from robobench.science.archive import AXES_V3, SKILLS_V3

    runs = a.entries
    repeats = len(a.seeds) * a.repeat
    cards = {
        e.source_sha256: grade(e.mission, e.success, e.status, e.collisions, e.metrics)
        for e in runs
    }
    missions: Data = {}
    means: dict[int, float] = {}
    for n in CATALOG:
        group = [e for e in runs if e.mission == n]
        wins = sum(e.success is True for e in group)
        done = len(group) == repeats and all(e.success is not None for e in group)
        points = [cards[e.source_sha256]["points"] for e in group]
        if done and None not in points:
            means[n] = fmean(points)
        missions[str(n)] = dict(
            observed=len(group),
            successes=wins,
            rate=100 * wins / repeats if done else None,
            points=means.get(n),
        )
    axes: dict[str, float | None] = dict.fromkeys(AXES_V3)
    complete = len(means) == len(CATALOG)
    if complete:
        for label, group_ids in SKILLS_V3.items():
            axes[label] = fmean(means[i] for i in group_ids)
        if all(e.collisions is not None for e in runs):
            axes["Sans collision"] = 100 * fmean(
                int(bool(e.success) and e.collisions == 0) for e in runs
            )
        for label, field, limit in (
            ("Marge en actions", "actions", "max_actions"),
            ("Marge en temps", "seconds", "max_seconds"),
        ):
            if all(getattr(e, field) is not None for e in runs):
                axes[label] = 100 * fmean(
                    max(0.0, 1 - getattr(e, field) / getattr(CATALOG[e.mission], limit))
                    if e.success
                    else 0.0
                    for e in runs
                )
    scored = sum(e.success is not None for e in runs)
    return dict(
        expected=repeats * len(CATALOG),
        observed=len(runs),
        scored=scored,
        successes=sum(e.success is True for e in runs),
        unscored=len(runs) - scored,
        score=fmean(means.values()) if complete else None,
        axes=axes,
        missions=missions,
        rubric=RUBRIC,
        breakdown=cards,
        graded=sum(c["points"] is not None for c in cards.values()),
    )
