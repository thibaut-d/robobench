"""Only the five v4 workcells use the contact-aware rubric."""

from __future__ import annotations

import math
from statistics import fmean
from typing import TYPE_CHECKING

from robobench.api import Data
from robobench.v4 import grading as base
from robobench.v4.catalog import MODULES
from robobench.v4.grading import evidence as evidence
from robobench.v4.grading import measured as measured

if TYPE_CHECKING:
    from robobench.science.archive import Archive

RUBRIC = "v4.1"
MEASUREMENTS = {
    "minor_contacts",
    "heavy_contacts",
    "peak_normal_n",
    "max_impulse_ns",
    "max_shift_m",
}


def allowed(n: int) -> set[str]:
    return base.allowed(n) | MEASUREMENTS


def grade(n: int, success: bool | None, status: str, collisions: int | None, m: Data) -> Data:
    card = base.grade(n, success, status, collisions, m)
    if n not in MODULES or card["points"] is None or status != "finished":
        return card
    if collisions is None or not MEASUREMENTS <= m.keys():
        return dict(points=None)
    for k in MEASUREMENTS:
        if type(m[k]) not in (int, float) or not math.isfinite(m[k]) or m[k] < 0:
            raise ValueError("Mesure de contact invalide")
    if (
        any(type(m[k]) is not int for k in ("heavy_contacts", "minor_contacts"))
        or m["heavy_contacts"] > collisions
    ):
        raise ValueError("Compteurs de contacts incohérents")
    heavy = 15 if m["heavy_contacts"] else 0
    incident = 25 if m.get("fallen") else 0
    major = card["major_penalty"]
    penalty = card["contact_penalty"]
    # Recover the unrounded completion fraction from the v4 counts.
    key, total = base.COUNTS[n]
    value = m[key]
    if n == 25:
        value += int(m["priority_first"]) + int(m["stock_report_correct"])
    if n == 26:
        value += 2 * int(m["loaded"]) + 2 * int(m["braked"])
    fraction = min(value / total, 1 if success else 0.95)
    return card | dict(
        points=round(fraction * (100 - penalty - incident - major - heavy), 6),
        contact_penalty=penalty + heavy,
        heavy_penalty=heavy,
        incident_penalty=incident,
    )


def scores(a: Archive) -> Data:
    from robobench.science.archive import SKILLS_V3

    summary = base.scores(a)
    cards = summary["breakdown"]
    missions = summary["missions"]
    for n in MODULES:
        group = [e for e in a.entries if e.mission == n]
        for e in group:
            cards[e.source_sha256] = grade(n, e.success, e.status, e.collisions, e.metrics)
        row = missions[str(n)]
        values = [cards[e.source_sha256]["points"] for e in group]
        row["points"] = fmean(values) if row["points"] is not None and None not in values else None
    summary.update(rubric=RUBRIC, graded=sum(c["points"] is not None for c in cards.values()))
    if any(m["points"] is None for m in missions.values()):
        summary.update(score=None, axes=dict.fromkeys(summary["axes"]))
    else:
        summary["score"] = fmean(m["points"] for m in missions.values())
        for label, ids in SKILLS_V3.items():
            summary["axes"][label] = fmean(missions[str(i)]["points"] for i in ids)
    return summary
