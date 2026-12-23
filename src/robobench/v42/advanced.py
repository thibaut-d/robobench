"""Private v4.2 checks on the historical visitor, harvest and wall physics."""

from __future__ import annotations

from collections import deque

import numpy as np

from robobench.api import Data
from robobench.mj.safety import _bounds, _parts
from robobench.v3 import harvest, wall
from robobench.v3.runtime import Rig as BaseRig


class _TrayWatch:
    """Last second at 100 Hz, using collision geometry and actual floor contacts."""

    SAMPLES = 101

    def __init__(self, r: BaseRig) -> None:
        self.parts = {k: _parts(r.m, r.m.body(k).id) for k in harvest.RIPE}
        self.window: dict[str, deque[tuple[bool, str]]] = {
            k: deque(maxlen=self.SAMPLES) for k in self.parts
        }
        edges = [r.m.geom("edge_" + axis + "1") for axis in ("x", "y")]
        self.limits = np.array([g.pos[i] - g.size[i] for i, g in enumerate(edges)])
        self.center = r.m.geom("tray_floor").pos[:2].copy()
        self.height = edges[0].pos[2] + edges[0].size[2]

    def sample(self, r: BaseRig) -> None:
        for key, window in self.window.items():
            low, high = _bounds(r.d, self.parts[key])
            # Allow up to 2 mm of contact compliance. A fruit may lie on its side.
            if key in r.contacts:
                reason = "held"
            elif (
                np.any(np.array(high[:2]) > self.limits + 0.002)
                or np.any(np.array(low[:2]) < 2 * self.center - self.limits - 0.002)
                or high[2] > self.height + 0.002
            ):
                reason = "outside"
            elif abs(low[2] - harvest.TRAY_Z) > 0.002:
                reason = "off_floor"
            else:
                reason = "ok"
            window.append((key in r.extra["tray"], reason))

    def reason(self, key: str) -> str:
        window = self.window[key]
        if len(window) < self.SAMPLES:
            return "short_window"
        for _, reason in reversed(window):
            if reason != "ok":
                return reason
        # A solitary solver tick without contact cannot invalidate an otherwise
        # settled fruit. Conversely, a fly-by or rim balance is not a deposit.
        if sum(supported for supported, _ in window) * 2 < len(window):
            return "unsupported"
        # Rolling along the floor within the closed tray is allowed.
        return "ok"

    def update(self, r: BaseRig, result: Data) -> None:
        reasons = {k: self.reason(k) for k in self.window}
        packed = sum(reason == "ok" for reason in reasons.values())
        result.update(
            packing_reasons=reasons,
            packing_window_s=max(0, len(next(iter(self.window.values()))) - 1) / 100,
            packed=packed,
            success=bool(
                packed == len(self.window)
                and set(r.extra["cut"]) == set(self.window)
                and set(self.window) <= r.grasped
                and not (result["torn"] or result["plant_hit"] or result["dropped"])
                and not (r.failed or r.contacts or r.collisions)
            ),
        )


class _PlacementWatch:
    """Track a released tile up to the original 0.3 s arming condition."""

    def __init__(self) -> None:
        self.held: set[str] = set()
        self.pending: dict[str, float] = {}
        self.failed = 0

    def sample(self, r: BaseRig) -> None:
        for key in self.held | self.pending.keys() | r.contacts.keys():
            if len(r.contacts.get(key, ())) == 2:
                # Picking a piece back up does not count as a fall.
                self.held.add(key)
                self.pending.pop(key, None)
                continue
            body = r.d.body(key)
            x, y, z = body.xpos
            on_site = abs(x - wall.CENTER) < 0.17 and abs(y) < 0.04 and z >= wall.BASE
            if key in self.held:
                self.held.remove(key)
                if on_site:
                    self.pending[key] = float(z)
            if key not in self.pending:
                continue
            if key in r.extra.get("armed", {}):
                # Subsequent failures belong only to the historical collapse counter.
                del self.pending[key]
            elif not on_site or self.pending[key] - z >= wall.PITCH or abs(body.xmat[4]) < 0.9:
                self.failed += 1
                del self.pending[key]


class Rig(BaseRig):
    """Keep the original contact guards, sensor feeds and actuator commands."""

    def __init__(self, number: int, seed: int = 42):
        if number not in (24, 27, 29):
            raise ValueError("Mission avancée inconnue")
        self._placements = _PlacementWatch()
        super().__init__(number, seed)
        if number == 27:
            self._tray = _TrayWatch(self)

    def step(self) -> None:
        super().step()
        if not self.warming and self.number == 29:
            self._placements.sample(self)
        elif not self.warming and self.number == 27:
            self._tray.sample(self)

    def verdict(self) -> Data:
        result = super().verdict()
        if self.number == 24:
            # The original observer only records views returned before first pickup.
            result["success"] = bool(
                result["success"]
                and result["observed_change"]
                and not (result["invalid"] or result["human_hit"])
            )
        elif self.number == 27:
            self._tray.update(self, result)
        elif self.number == 29:
            result["failed_placements"] = self._placements.failed
        return result
