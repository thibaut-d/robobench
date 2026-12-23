"""Privileged positioning, with grip adaptation from measured opening only."""

from collections.abc import Callable

from .runtime import Rig
from .scene import DEST, SOURCE, TOP, Y

PROBE = 1.25


def holding_force(mm: float) -> float:
    """A calibration curve for the common 62 mm nominal width."""
    return round(min(4.4, max(1.5, 1.7 + 0.60 * (mm - 58.0) + 0.55 * max(0.0, mm - 60.4))), 1)


def reference(r: Rig, phase: Callable[[int, str], None], observe: Callable[[str], None]) -> None:
    bot = r.robot
    observe("mast")
    for i, y in enumerate(Y):
        phase(i, "approach")
        r.move(SOURCE, y, 1.015)
        observe("wrist")
        r.move(SOURCE, y, TOP + 0.032)
        phase(i, "probe")
        bot.close_gripper(PROBE)
        width = float(bot.get_gripper_width()["width_mm"])
        goal = holding_force(width)
        phase(i, "adjust")
        bot.close_gripper(goal)
        print(
            i,
            "probe mm",
            round(width, 3),
            "target N",
            goal,
            "measured",
            round(r.filtered, 3),
            flush=True,
        )
        phase(i, "lift")
        r.move(SOURCE, y, 0.965)
        phase(i, "transfer")
        r.move(DEST, y, 0.965)
        phase(i, "lower")
        r.move(DEST, y, TOP + 0.038)
        phase(i, "release")
        bot.open_gripper()
        phase(i, "retreat")
        r.move(DEST, y, 1.0)
    phase(len(Y) - 1, "finish")
    bot.move_arm_to_pose("stow")
    observe("mast")
