"""Private final-destination accounting, independent of any proposed material label."""

from collections import Counter

from robobench.api import Data
from robobench.sorting.scene import BINS, CONTROL

from .scene import BATCH, KEYS


def grade(
    dest: dict[str, str],
    seconds: float,
    completed: bool,
    collisions: int = 0,
    handled: tuple[str, ...] = (),
) -> Data:
    expected = {k: p.stream for k, p in zip(KEYS, BATCH, strict=True)}
    targets = Counter(expected.values())
    got = Counter(dest.get(k, "line") for k in KEYS)
    right = Counter(s for k, s in expected.items() if dest.get(k) == s)
    streams = {
        s: dict(
            targets=targets[s],
            received=got[s],
            correct=right[s],
            purity=right[s] / got[s] if got[s] else None,
            recovery=right[s] / targets[s] if targets[s] else None,
        )
        for s in BINS
    }
    useful = sum(right[s] for s in BINS)
    losses = Counter(
        dest.get(k, "line") for k, s in expected.items() if s != CONTROL and dest.get(k) != s
    )
    touched = sum(k in handled and s == CONTROL for k, s in expected.items())
    mistakes = sum(got[s] - right[s] for s in BINS)
    return dict(
        success=completed and not collisions and not touched and sum(right.values()) == len(KEYS),
        complete=completed,
        streams=streams,
        useful=useful,
        control=right[CONTROL],
        control_handled=touched,
        misplaced=mistakes,
        losses=dict(losses),
        dropped=got["floor"],
        remaining=got["line"],
        collisions=collisions,
        recovery=useful / (len(KEYS) - targets[CONTROL]),
        useful_per_minute=60 * useful / seconds if seconds > 0 else None,
    )
