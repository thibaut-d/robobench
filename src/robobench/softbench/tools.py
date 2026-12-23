"""Public interface of the force-controlled fixture."""

from robobench.api import Data, Level, Robot, catalog, number, validate

LIMIT = 5.0
DISABLED = {"move_forward", "move_backward", "rotate"}
EXTRA = {
    "close_gripper": "Régler le serrage en N par doigt. Répéter pour changer la consigne.",
    "get_gripper_force": "Force normale par doigt et moyenne, en N.",
    "get_gripper_width": "Écartement des surfaces intérieures des patins, en mm.",
    "get_wrist_force_torque": "Efforts bruts à la bride, repère du capteur, poids de la pince inclus.",
}


def tools(level: Level) -> list[Data]:
    return [t for t in catalog(level) if t["name"] not in DISABLED and t["name"] not in EXTRA] + [
        dict(
            name=name,
            description=desc,
            parameters=dict(
                type="object", required=list(props), properties=props, additionalProperties=False
            ),
        )
        for name, desc in EXTRA.items()
        for props in [({"force": number(0.2, LIMIT)} if name == "close_gripper" else {})]
    ]


def check(name: str, args: Data, level: Level) -> None:
    if name in DISABLED:
        raise ValueError("Base fixe")
    if name not in EXTRA:
        validate(name, args, level)
        return
    if not isinstance(args, dict):
        raise ValueError("Arguments invalides")
    if name == "close_gripper":
        if (
            set(args) != {"force"}
            or type(args["force"]) not in (int, float)
            or not 0.2 <= args["force"] <= LIMIT
        ):
            raise ValueError("Consigne attendue entre 0,2 et 5 N par doigt")
    elif args:
        raise ValueError("Aucun argument attendu")


class ForceRobot(Robot):
    @property
    def tools(self) -> list[Data]:
        return tools(self.level)

    def call(self, name: str, args: Data) -> Data:
        check(name, args, self.level)
        return self.transport.call(name, args)

    def close_gripper(self, force: float = 1.0) -> Data:
        return self.call("close_gripper", dict(force=force))

    def get_gripper_force(self) -> Data:
        return self.call("get_gripper_force", {})

    def get_gripper_width(self) -> Data:
        return self.call("get_gripper_width", {})

    def get_wrist_force_torque(self) -> Data:
        return self.call("get_wrist_force_torque", {})
