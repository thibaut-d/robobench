"""The fixed sorting station adds two bounded commands to the shared camera and arm tools."""

from robobench.api import Data, Level, Robot, catalog, number, validate

EXTRA = {
    "set_belt_speed": (
        "speed",
        0.0,
        0.2,
        "Consigne du tapis en m/s, 0 pour freiner jusqu’à l’arrêt.",
    ),
    "wait_belt": (
        "seconds",
        0.01,
        10.0,
        "Avancer la simulation du poste de cette durée en secondes.",
    ),
}
DRIVE = {"move_forward", "move_backward", "rotate"}


def tools(level: Level) -> list[Data]:
    return [t for t in catalog(level) if t["name"] not in DRIVE] + [
        dict(
            name=name,
            description=desc,
            parameters=dict(
                type="object",
                required=[key],
                additionalProperties=False,
                properties={key: number(lo, hi)},
            ),
        )
        for name, (key, lo, hi, desc) in EXTRA.items()
    ]


def check(name: str, args: Data, level: Level) -> None:
    if name in DRIVE:
        raise ValueError("Base fixe")
    if name not in EXTRA:
        validate(name, args, level)
        return
    key, lo, hi, _ = EXTRA[name]
    if (
        not isinstance(args, dict)
        or set(args) != {key}
        or type(args[key]) not in (int, float)
        or not lo <= args[key] <= hi
    ):
        raise ValueError(f"{key} hors limites")


class SortingRobot(Robot):
    @property
    def tools(self) -> list[Data]:
        return tools(self.level)

    def call(self, name: str, args: Data) -> Data:
        check(name, args, self.level)
        return self.transport.call(name, args)

    def set_belt_speed(self, speed: float) -> Data:
        return self.call("set_belt_speed", dict(speed=speed))

    def wait_belt(self, seconds: float) -> Data:
        return self.call("wait_belt", dict(seconds=seconds))
