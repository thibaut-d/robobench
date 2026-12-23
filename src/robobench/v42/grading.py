"""Reconcile the reported completion and the score without changing old archives."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from statistics import fmean
from typing import TYPE_CHECKING

from robobench.api import Data
from robobench.v41 import grading as previous
from robobench.v41.grading import MEASUREMENTS as MEASUREMENTS
from robobench.v41.grading import allowed as allowed

from .catalog import CATALOG
from .catalog import VERSION as RUBRIC
from .evidence import stable_buffer

if TYPE_CHECKING:
    from robobench.science.archive import Archive

ADDITIONAL = {
    8: {"loaded_distance_m"},
    10: {"observed_before", "observed_after"},
    27: {"packing_window_s"},
    29: {"failed_placements"},
}


def evidence(run: Data, history: list[Data]) -> Data:
    facts = previous.evidence(run, history)
    if run["mission"] == 17 and history and run.get("success") is not None:
        facts["handling_ok"] = stable_buffer(history)
    return facts


def measured(folder: Path, run: Data) -> Data:
    m = dict(run.get("metrics", {}))
    path = folder / "truth.jsonl"
    if path.exists() and run["success"] is not None:
        m.update(evidence(run, [json.loads(row) for row in path.read_bytes().splitlines()]))
    return m


def progress(n: int, m: Data) -> float:
    if n == 25:
        return (m["packed"] + int(m["priority_first"]) + int(m["stock_report_correct"])) / 9
    if n == 26:
        return (2 * int(m["loaded"]) + 2 * int(m["braked"]) + m["first_handled"]) / 8
    if n == 28:
        return (m["accepted"] + int(m["isolated"])) / 6
    raise ValueError("Mission sans fraction composée")


def grade(n: int, success: bool | None, status: str, collisions: int | None, m: Data) -> Data:
    inputs = m
    if n in (12, 16) and m.get("damaged", 0) and m.get("protected_shift_m", 0) > 0.005:
        # Monitor.damage already contains the shifted neighbour. Keep the raw measurement.
        inputs = m | {"protected_shift_m": 0.0}
    if n == 24 and not m.get("human_hit") and status == "finished" and success is not None:
        if type(m.get("observed_change")) is not bool:
            return dict(points=None)
        if not m["observed_change"]:
            if success:
                raise ValueError("Changement non observé")
            # Use the same 80% cap as an incomplete intervention.
            inputs = m | {"returned": False}
    if n == 29 and status == "finished" and success is not None:
        missed = m.get("failed_placements")
        if missed is None or "collapses" not in m:
            return dict(points=None)
        if type(missed) is not int or missed < 0:
            raise ValueError("Déposes invalides")
        inputs = m | {"collapses": m["collapses"] + missed}
    card = previous.grade(n, success, status, collisions, inputs)
    if n not in (25, 26, 28) or "completion" not in card:
        return card
    # The validated legacy card provides incident deductions only. Recompute
    # both outputs from one exact fraction, rounding just at the boundary.
    fraction = min(progress(n, m), 1.0 if success else 0.95)
    left = 100 - card["contact_penalty"] - card["incident_penalty"] - card["major_penalty"]
    return card | dict(points=round(fraction * max(0, left), 6), completion=round(fraction, 6))


def scores(
    a: Archive, *, judge: Callable[[int, bool | None, str, int | None, Data], Data] = grade
) -> Data:
    from robobench.science.archive import AXES_V3, SKILLS_V3

    runs = a.entries
    repeats = len(a.seeds) * a.repeat
    cards = {
        e.source_sha256: judge(e.mission, e.success, e.status, e.collisions, e.metrics)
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
