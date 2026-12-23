"""Private end-of-session feedback for the fixed station over local IPC."""

from pathlib import Path

from robobench.api import Level
from robobench.journal import save
from robobench.softbench.development import host
from robobench.v3.__main__ import dump

from . import MISSIONS, VERSION
from .judge import evaluate
from .record import Trace, fingerprint
from .runtime import Rig


class Measurements(Trace):
    def tick(self) -> None:
        super().tick()
        # A development client has no reference phase or target item.
        self.q.pop()
        self.rows[-1].pop("phase")
        self.rows[-1].pop("i")


def serve(folder: Path, port: int, level: Level, headless: bool, n: int, seed: int) -> None:
    mission = MISSIONS[n]
    config = dict(
        protocol=VERSION,
        mission=n,
        scene=mission.scene,
        seed=seed,
        prompt=mission.prompt,
        scene_sha256=fingerprint(n, seed),
        max_actions=mission.max_actions,
        max_seconds=mission.max_seconds,
    )
    rig = Rig(n, seed)
    trace = Measurements(rig)
    elapsed = host(
        folder,
        port,
        level,
        headless,
        rig,
        config,
        max_actions=mission.max_actions,
        max_seconds=mission.max_seconds,
    )
    report = evaluate(n, seed, trace.rows)
    warnings = rig.d.warning.number.tolist()
    success = bool(
        report["physical_success"]
        and elapsed <= mission.max_seconds
        and rig.actions <= mission.max_actions
        and not rig.contacts
        and not rig.collisions
        and not any(warnings)
    )
    with (folder / "measurements.jsonl").open("x", encoding="utf8") as file:
        for row in trace.rows:
            print(dump(row), file=file)
    save(
        folder / "verdict.json",
        dict(
            **report,
            success=success,
            wall_seconds_to_last_command=elapsed,
            actions=rig.actions,
            collisions=rig.collisions,
            warnings=warnings,
        ),
    )
