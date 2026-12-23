"""One interface for belt speed and grip force."""

from robobench.api import Data, Level
from robobench.softbench import tools as grip
from robobench.sorting import tools as belt


def check(name: str, args: Data, level: Level) -> None:
    if name == "close_gripper" and args == {}:
        return
    (belt.check if name in belt.EXTRA else grip.check)(name, args, level)


def tools(level: Level) -> list[Data]:
    result = grip.tools(level)
    for tool in result:
        if tool["name"] == "close_gripper":
            tool["parameters"]["required"] = []
            tool["description"] += " Sans force, fermeture standard pour objets rigides uniquement."
    return result + [t for t in belt.tools(level) if t["name"] in belt.EXTRA]


class Robot(grip.ForceRobot, belt.SortingRobot):
    @property
    def tools(self) -> list[Data]:
        return tools(self.level)

    def call(self, name: str, args: Data) -> Data:
        check(name, args, self.level)
        return self.transport.call(name, args)

    def close_gripper(self, force: float | None = None) -> Data:
        return self.call("close_gripper", {} if force is None else dict(force=force))
