"""Only the café differs from the frozen v3.1 rubric."""

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .archive import Archive
from . import grading

type Row = dict[str, Any]
RUBRIC = "v3.2"
MEASURES = {
    "correct",
    "other_objects_untouched",
    "released",
    "stowed",
    "fallen",
    "max_drift_mm",
    "contact_episodes",
    "extended_episodes",
}


def evidence(run: Row, history: list[Row]) -> Row:
    if run["mission"] == 22:
        # The two distractors must not be lifted. Bilateral transport is judged per item.
        history = [dict(time=s["time"], collisions=s["collisions"]) for s in history]
    return grading.evidence(run, history)


def measured(folder: Path, run: Row) -> Row:
    path = folder / "truth.jsonl"
    if run["mission"] != 22:
        return grading.measured(folder, run)
    if not path.is_file() or run["success"] is None:
        return dict(run.get("metrics", {}))
    history = [json.loads(line) for line in path.read_bytes().splitlines()]
    return dict(run["metrics"]) | evidence(run, history)


def grade(n: int, success: bool | None, status: str, collisions: int | None, m: Row) -> Row:
    if n != 22 or status != "finished" or success is None or collisions is None:
        return grading.grade(n, success, status, collisions, m)
    count = m.get("correct")
    if count is None or any(
        k not in m for k in ("released", "stowed", "fallen", "other_objects_untouched")
    ):
        return dict(points=None)
    if type(count) is not int or not 0 <= count <= 12:
        raise ValueError("Nombre de pièces du café invalide")
    if any(
        type(m[k]) is not bool for k in ("released", "stowed", "fallen", "other_objects_untouched")
    ):
        raise ValueError("Indicateur du café invalide")
    complete = (
        count == 12
        and m["released"]
        and m["stowed"]
        and m["other_objects_untouched"]
        and not m["fallen"]
        and not collisions
    )
    if complete != success:
        raise ValueError("Verdict du café incompatible avec les mesures")
    total = m.get("contact_episodes", 0 if not collisions else None)
    long = m.get("extended_episodes", 0 if not collisions else None)
    if total is None or long is None:
        return dict(points=None)
    if (
        type(total) is not int
        or type(long) is not int
        or not 0 <= long <= total <= collisions
        or bool(total) != bool(collisions)
    ):
        raise ValueError("Épisodes du café incohérents")
    fraction = (count / 12) if m["released"] else 0.0
    if not m["stowed"]:
        fraction = min(fraction, 0.8)
    contact = min(20, 2 * total + 3 * long)
    incident = 10 * int(m["fallen"])
    major = 25 * int(not m["other_objects_untouched"])
    return dict(
        points=round(fraction * (100 - contact - incident - major), 6),
        completion=round(fraction, 6),
        contact_penalty=contact,
        incident_penalty=incident,
        major_penalty=major,
        episodes=total,
        extended=long,
    )


def scores(a: "Archive") -> Row:
    from statistics import fmean

    from robobench.protocol32 import CATALOG

    from .archive import AXES_V3, SKILLS_V3

    expected = len(a.seeds) * a.repeat
    entries = a.entries
    cards = {
        r.source_sha256: grade(r.mission, r.success, r.status, r.collisions, r.metrics)
        for r in entries
    }
    values = {}
    missions = {}
    for n in CATALOG:
        group = [r for r in entries if r.mission == n]
        wins = sum(r.success is True for r in group)
        done = len(group) == expected and all(r.success is not None for r in group)
        points = [cards[r.source_sha256]["points"] for r in group]
        if done and None not in points:
            values[n] = fmean(points)
        missions[str(n)] = dict(
            observed=len(group),
            successes=wins,
            rate=100 * wins / expected if done else None,
            points=values.get(n),
        )
    axes: dict[str, float | None] = dict.fromkeys(AXES_V3)
    complete = len(values) == len(CATALOG)
    if complete:
        for name, numbers in SKILLS_V3.items():
            axes[name] = fmean(values[n] for n in numbers)
        axes["Sans collision"] = 100 * fmean(
            int(bool(r.success) and r.collisions == 0) for r in entries
        )
        for label, field, limit in (
            ("Marge en actions", "actions", "max_actions"),
            ("Marge en temps", "seconds", "max_seconds"),
        ):
            if all(getattr(r, field) is not None for r in entries):
                axes[label] = 100 * fmean(
                    max(0.0, 1 - getattr(r, field) / getattr(CATALOG[r.mission], limit))
                    if r.success
                    else 0.0
                    for r in entries
                )
    scored = sum(r.success is not None for r in entries)
    return dict(
        expected=expected * len(CATALOG),
        observed=len(entries),
        scored=scored,
        successes=sum(r.success is True for r in entries),
        unscored=len(entries) - scored,
        score=fmean(values.values()) if complete else None,
        axes=axes,
        missions=missions,
        rubric=RUBRIC,
        breakdown=cards,
        graded=sum(c["points"] is not None for c in cards.values()),
    )
