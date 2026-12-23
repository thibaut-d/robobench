"""Known fixtures. The rank decision uses only instrument readings."""

from collections.abc import Callable

from robobench.softbench.reference import PROBE, holding_force
from robobench.softbench.scene import DEST, TOP

from .runtime import Rig
from .scene import MODULE_HEIGHT, ROWS, sources


def ranks(widths: list[float]) -> list[int]:
    ordered = sorted(widths)
    if any(b - a < 0.25 for a, b in zip(ordered, ordered[1:], strict=False)):
        raise ValueError("Mesures trop proches pour classer les blocs")
    return [ordered.index(v) for v in widths]


def reference(r: Rig, phase: Callable[[int, str], None], observe: Callable[[str], None]) -> None:
    bot = r.robot
    n = r.n
    observe("mast")
    pts = sources(n)
    slots = list(range(len(pts)))
    readings = []
    if n == 32:
        for i, (x, y) in enumerate(pts):
            phase(i, "approach")
            r.move(x, y, 1.015)
            observe("wrist")
            r.move(x, y, TOP + 0.032)
            phase(i, "probe")
            bot.close_gripper(PROBE)
            readings.append(float(bot.get_gripper_width()["width_mm"]))
            phase(i, "compare")
            bot.open_gripper()
            r.move(x, y, 1.0)
        slots = ranks(readings)
        print("Ouvertures", readings, "cibles", slots, flush=True)
    for i, (x, y) in enumerate(pts):
        offset = -0.014 if n == 33 and i >= 2 else 0.0
        x += offset
        dy = ROWS[n][slots[i]]
        phase(i, "approach")
        r.move(x, y, 1.015)
        observe("wrist")
        foam = n == 33 and i < 2
        r.move(x, y, TOP + 0.032 + (MODULE_HEIGHT if foam else 0.0))
        phase(i, "adjust")
        goal = (
            PROBE if n == 31 else holding_force(readings[i]) if n == 32 else 2.2 if i >= 2 else 1.55
        )
        bot.close_gripper(goal)
        print(i, goal, round(r.width, 2), round(r.filtered, 2), flush=True)
        phase(i, "lift")
        clearance = 1.015 if foam else 0.965
        r.move(x, y, clearance)
        phase(i, "transfer")
        r.move(DEST + offset, dy, clearance)
        phase(i, "lower")
        r.move(DEST + offset, dy, TOP + 0.038)
        phase(i, "release")
        bot.open_gripper()
        phase(i, "retreat")
        r.move(DEST + offset, dy, 1.0)
    phase(len(pts) - 1, "finish")
    bot.move_arm_to_pose("stow")
    observe("mast")
