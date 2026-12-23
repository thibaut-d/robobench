"""Private, sensor-trace-based verdict independent of the reference waypoints."""

import numpy as np

from robobench.api import Data
from robobench.softbench.scene import DEST, TOP

from .scene import ROWS, stiffness


def starts(mask: np.ndarray) -> np.ndarray:
    return np.flatnonzero(mask & ~np.r_[False, mask[:-1]])


def evaluate(n: int, seed: int, rows: list[Data]) -> Data:
    centres = np.asarray([s["centres"] for s in rows])
    tool = np.asarray([s["pad_z"] for s in rows])
    load = np.asarray([s["target_n"] for s in rows])
    young = stiffness(n, seed)
    doubles = len(starts(np.array([len(s["touched"]) > 1 for s in rows])))
    airborne = centres[:, :, 2] > TOP + 0.041
    unpacked = True
    if n == 33:
        # A foam resting on a module already clears the bench by 52 mm.
        lifted = centres[:, :2, 2] > centres[0, :2, 2] + 0.015
        airborne[:, :2] &= np.maximum.accumulate(lifted, axis=0)
        first = next((j for j, s in enumerate(rows) if any(i >= 2 for i in s["touched"])), None)
        unpacked = False
        if first is not None and first > 0:
            parked = centres[first - 1, :2]
            targets = np.array([[DEST, y] for y in ROWS[n][:2]])
            xy = parked[np.argsort(-parked[:, 1]), :2]
            unpacked = bool(
                np.all(np.linalg.norm(xy - targets, axis=1) < 0.01)
                and np.all(abs(parked[:, 2] - TOP - 0.026) < 0.003)
                and not rows[first - 1]["touched"]
            )
    multi = len(starts(airborne.sum(axis=1) > 1))
    results = []
    used = set()
    probes = []
    lifts = []
    for i in range(len(ROWS[n])):
        p = centres[:, i]
        stable = (
            len(rows) >= 50
            and np.ptp(p[-50:], axis=0).max() < 0.001
            and abs(p[-1, 2] - TOP - 0.026) < 0.003
        )
        slot = min(range(len(ROWS[n])), key=lambda j: abs(p[-1, 1] - ROWS[n][j]))
        distance = float(np.linalg.norm(p[-1, :2] - [DEST, ROWS[n][slot]]))
        correct = slot not in used and (
            slot == sorted(young).index(young[i]) if n == 32 else (slot < 2) == (i < 2)
        )
        used.add(slot)
        up = np.flatnonzero(airborne[:, i])
        held = np.array([s["bilateral"] == [i] for s in rows])
        grasps = starts(held & (load > 0))
        first = int(grasps[0]) if len(grasps) else len(rows) - 1
        drift = float(np.linalg.norm(p[: first + 1] - p[0], axis=1).max())
        lift = float(p[:, 2].max() - p[0, 2])
        slip = None
        secure = False
        if len(up):
            lifts.append(int(up[0]))
            section = slice(up[0], up[-1] + 1)
            slip = float(np.ptp(tool[section] - p[section, 2]))
            secure = bool(held[section].all() and slip < 0.005)
        width = None
        if n == 32 and len(grasps) >= 2:
            probe = np.flatnonzero(held[: grasps[1]] & (load[: grasps[1]] == 1.25))
            if len(probe) >= 24 and np.all(np.diff(probe[-24:]) == 1):
                probes.append(int(probe[-1]))
                width = rows[probe[-1]]["width_mm"]
        strain = max(s["compression"][i] for s in rows)
        recovered = abs(rows[-1]["compression"][i]) < 0.02
        passed = bool(
            correct
            and stable
            and (n != 33 or i < 2 or rows[-1]["board_up"][i - 2] > 0.99)
            and distance < 0.01
            and lift > 0.12
            and secure
            and recovered
            and strain <= (0.15 if n == 31 else 0.20)
            and (n != 33 or drift <= 0.005)
            and (n != 32 or (len(grasps) == 2 and width is not None))
        )
        results.append(
            dict(
                slot=slot + 1,
                young_pa=young[i] if i < len(young) else None,
                error_mm=distance * 1000,
                lift_mm=lift * 1000,
                slip_mm=slip * 1000 if slip is not None else None,
                stable=bool(stable),
                secure=secure,
                recovered=recovered,
                peak_compression_pct=100 * strain,
                neighbour_drift_mm=drift * 1000,
                grasps=len(grasps),
                probe_width_mm=width,
                success=passed,
            )
        )
    compared = n != 32 or (len(probes) == 3 and len(lifts) == 3 and max(probes) < min(lifts))
    return dict(
        samples=results,
        **({"foams_parked_first": unpacked} if n == 33 else {}),
        double_contacts=doubles,
        multiple_lifts=multi,
        palpations=len(probes),
        physical_success=bool(
            unpacked
            and compared
            and not doubles
            and not multi
            and all(s["success"] for s in results)
        ),
    )
