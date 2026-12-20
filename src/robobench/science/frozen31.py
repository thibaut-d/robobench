"""Original v1-v3.1 aggregation. Its exact source is covered by the freeze test."""

from statistics import fmean

from .archive import (
    AXES,
    AXES_V2,
    AXES_V3,
    CATALOG,
    MISSIONS,
    SKILLS,
    SKILLS_V2,
    SKILLS_V3,
    TASKS,
    Archive,
    Row,
    grading,
    tasks,
)


def scores(a: Archive) -> Row:
    records = a.entries
    graded = a.graded
    scope = tasks(a.version)
    v2 = a.version == "robobench-v2"
    v3 = a.version == "robobench-v3"
    expected = len(scope) * len(a.seeds) * a.repeat
    scored = sum(r.success is not None for r in records)
    complete = scored == expected
    by_mission = {n: [r for r in records if r.mission == n] for n in scope}
    rates = {
        n: 100 * fmean(int(bool(r.success)) for r in group)
        for n, group in by_mission.items()
        if len(group) == len(a.seeds) * a.repeat and all(r.success is not None for r in group)
    }
    values = rates
    extra: Row = {}
    if graded:
        components = {
            r.source_sha256: grading.grade(r.mission, r.success, r.status, r.collisions, r.metrics)
            for r in records
        }
        values = {}
        for n in rates:
            points = [components[r.source_sha256]["points"] for r in by_mission[n]]
            if None not in points:
                values[n] = fmean(points)
        complete = complete and len(values) == len(scope)
        extra = dict(
            rubric=grading.RUBRIC,
            breakdown=components,
            graded=sum(c["points"] is not None for c in components.values()),
        )
    axes: dict[str, float | None] = dict.fromkeys(AXES_V3 if v3 else AXES_V2 if v2 else AXES)
    if complete:
        skills = SKILLS_V3 if v3 else SKILLS_V2 if v2 else SKILLS
        for key, group in skills.items():
            axes[key] = fmean(values[n] for n in group)
        if v2:
            challenges = [r for r in records if r.mission not in TASKS]
            if all("damaged" in r.metrics for r in challenges):
                axes["Sans dommage"] = 100 * fmean(
                    int(r.metrics["damaged"] == 0) for r in challenges
                )
        if all(r.collisions is not None for r in records):
            axes["Sans collision"] = 100 * fmean(
                int(bool(r.success) and r.collisions == 0) for r in records
            )
        for metric, field, budget in (
            ("Marge en actions", "actions", "max_actions"),
            ("Marge en temps", "seconds", "max_seconds"),
        ):
            if all(getattr(r, field) is not None for r in records):
                axes[metric] = 100 * fmean(
                    max(
                        0.0,
                        1
                        - getattr(r, field)
                        / getattr((CATALOG if v3 else MISSIONS)[r.mission], budget),
                    )
                    if r.success
                    else 0.0
                    for r in records
                )
    return dict(
        expected=expected,
        observed=len(records),
        scored=scored,
        successes=sum(r.success is True for r in records),
        unscored=len(records) - scored,
        score=fmean(values.values()) if complete else None,
        **extra,
        axes=axes,
        missions={
            str(n): dict(
                observed=len(group),
                successes=sum(r.success is True for r in group),
                rate=rates.get(n),
                **({"points": values.get(n)} if graded else {}),
            )
            for n, group in by_mission.items()
        },
    )
