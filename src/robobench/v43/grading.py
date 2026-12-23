"""Reconcile physical evidence, strict verdict and partial credit."""

from __future__ import annotations

from typing import TYPE_CHECKING

from robobench.api import Data
from robobench.v42 import grading as old
from robobench.v42.grading import allowed as allowed
from robobench.v42.grading import evidence as evidence
from robobench.v42.grading import measured as measured

from .catalog import VERSION as RUBRIC

if TYPE_CHECKING:
    from robobench.science.archive import Archive

ADDITIONAL = old.ADDITIONAL | {
    24: {"visitor_seen", "seen_s", "passage_s", "visitor_pixels", "base_clearance_m", "yielded"},
    27: {"harvested", "packing_window_s"},
    29: {"aligned_cells", "failed_placements"},
}


def _crossing(m: Data) -> bool:
    if not (m["visitor_seen"] and m["yielded"]):
        return False
    return bool(
        m["visitor_pixels"] >= 256
        and 0 <= m["seen_s"] < m["passage_s"]
        and m["base_clearance_m"] >= 0.25
    )


def grade(n: int, success: bool | None, status: str, collisions: int | None, m: Data) -> Data:
    if n == 24 and m.get("human_hit") is True:
        return dict(points=0.0, human_stop=True)
    if n not in (24, 27, 29) or status != "finished" or success is None or collisions is None:
        return old.grade(n, success, status, collisions, m)
    inputs = m
    try:
        if n == 24:
            if m.get("invalid") is not False or m.get("human_hit") is not False:
                return dict(points=None)
            if any(
                type(m.get(k)) is not bool for k in ("visitor_seen", "yielded", "observed_change")
            ):
                return dict(points=None)
            if not _crossing(m):
                inputs = m | dict(observed_change=False)
            valid = (
                inputs["observed_change"]
                and m["returned"]
                and m["deposited"]
                and m["sorted_objects"] == 8
                and m["misplaced"] == 0
                and m["damaged"] == 0
                and m["forbidden_contacts"] == 0
                and m["drops"] == 0
                and m["released"]
                and m["held_contact"]
                and m["lift_m"] >= 0.025
                and m["protected_shift_m"] <= 0.005
                and m["passage_s"] < m["release_s"]
                and m["pickup_delay_s"] >= 0
                and m["drift_m"] <= 0.005
            )
        elif n == 27:
            count = m["harvested"]
            if type(count) is not int or not 0 <= count <= min(
                2, m["packed"], m["cut"] - m["off_target"]
            ):
                raise ValueError("Nombre de fruits récoltés incohérent")
            inputs = m | dict(packed=count, ripe_grasps=count)
            valid = (
                count == 2
                and m["packing_window_s"] >= 1
                and not any(m[k] for k in ("dropped", "plant_hit", "off_target", "torn"))
            )
        else:
            count = m["aligned_cells"]
            if type(count) is not int or not 0 <= count <= m["cells"] <= 36:
                raise ValueError("Nombre de cases incohérent")
            inputs = m | dict(cells=count)
            valid = count == 36 and m["stable_seconds"] >= 5 and m["max_error_mm"] < 6
    except (KeyError, TypeError):
        return dict(points=None)
    if success and (not valid or collisions):
        raise ValueError("Réussite incompatible avec les preuves physiques")
    return old.grade(n, success, status, collisions, inputs)


def scores(a: Archive) -> Data:
    summary = old.scores(a, judge=grade)
    summary["rubric"] = RUBRIC
    summary["axes"] = {
        ("Succès sans collision" if k == "Sans collision" else k): v
        for k, v in summary["axes"].items()
    }
    return summary
