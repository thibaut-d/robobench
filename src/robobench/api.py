"""Catalogue partagé par les clients et le processus Kit. Dépend uniquement de Python."""

from __future__ import annotations

import math
from copy import deepcopy
from typing import Any, Literal, Protocol

type Data = dict[str, Any]
type Camera = Literal["mast", "wrist"]
type Level = Literal["A", "B", "C"]


class Transport(Protocol):
    def call(self, name: str, args: Data) -> Data: ...


class Robot:
    def __init__(self, transport: Transport, level: Level = "C"):
        self.transport, self.level = transport, level

    def call(self, name: str, args: Data) -> Data:
        validate(name, args, self.level)
        return self.transport.call(name, args)

    def observe(self, camera: Camera) -> Data:
        return self.call("observe", dict(camera=camera))

    def get_depth_at_pixel(self, camera: Camera, u: int, v: int) -> Data:
        return self.call("get_depth_at_pixel", dict(camera=camera, u=u, v=v))

    def get_point_in_robot_frame(self, camera: Camera, u: int, v: int) -> Data:
        return self.call("get_point_in_robot_frame", dict(camera=camera, u=u, v=v))

    def get_lidar(self) -> Data:
        return self.call("get_lidar", {})

    def get_odometry(self) -> Data:
        return self.call("get_odometry", {})

    def get_robot_state(self) -> Data:
        return self.call("get_robot_state", {})

    def move_forward(self, distance: float) -> Data:
        return self.call("move_forward", dict(distance=distance))

    def move_backward(self, distance: float) -> Data:
        return self.call("move_backward", dict(distance=distance))

    def rotate(self, angle: float) -> Data:
        return self.call("rotate", dict(angle=angle))

    def move_arm(
        self,
        x: float,
        y: float,
        z: float,
        orientation: list[float],
        frame: Literal["robot", "world"],
    ) -> Data:
        return self.call("move_arm", dict(x=x, y=y, z=z, orientation=orientation, frame=frame))

    def move_arm_to_pose(self, name: Literal["stow", "home"]) -> Data:
        return self.call("move_arm_to_pose", dict(name=name))

    def open_gripper(self) -> Data:
        return self.call("open_gripper", {})

    def close_gripper(self) -> Data:
        return self.call("close_gripper", {})

    def stop(self) -> Data:
        return self.call("stop", {})


def choices(*values: str) -> Data:
    return {"type": "string", "enum": list(values)}


def number(low: float, high: float) -> Data:
    return {"type": "number", "minimum": low, "maximum": high}


PIXEL = {"type": "integer", "minimum": 0, "maximum": 8191}
CAM = choices("mast", "wrist")
DIST = number(0.001, 2)
COORD = number(-4, 4)
PARAMS: dict[str, Data] = {
    "observe": {"camera": CAM},
    "get_depth_at_pixel": {"camera": CAM, "u": PIXEL, "v": PIXEL},
    "get_point_in_robot_frame": {"camera": CAM, "u": PIXEL, "v": PIXEL},
    "get_lidar": {},
    "get_odometry": {},
    "get_robot_state": {},
    "move_forward": {"distance": DIST},
    "move_backward": {"distance": DIST},
    "rotate": {"angle": number(-math.pi, math.pi)},
    "move_arm": {
        "x": COORD,
        "y": COORD,
        "z": number(0, 3),
        "orientation": {"type": "array", "items": number(-1, 1), "minItems": 4, "maxItems": 4},
        "frame": choices("robot", "world"),
    },
    "move_arm_to_pose": {"name": choices("stow", "home")},
    "open_gripper": {},
    "close_gripper": {},
    "stop": {},
}
DESCRIPTIONS = {
    "observe": "Capture RGB PNG de la caméra du mât ou du poignet.",
    "get_depth_at_pixel": "Profondeur en mètres au pixel (colonne u, ligne v), origine supérieure gauche.",
    "get_point_in_robot_frame": "Point 3D en mètres, repère robot x avant, y gauche, z haut.",
    "get_lidar": "Distances du balayage horizontal en mètres.",
    "get_odometry": "Odométrie des roues depuis le départ.",
    "get_robot_state": "État proprioceptif du bras, de la base et de la pince.",
    "move_forward": "Avancer en mètres, bras replié (stow).",
    "move_backward": "Reculer en mètres, bras replié (stow).",
    "rotate": "Tourner sur place en radians, positif vers la gauche, bras replié.",
    "move_arm": "Centre de prise en mètres, repère robot ou world (odométrie initiale). Quaternion unitaire [w,x,y,z], [0,0,1,0] vers le bas. Base arrêtée.",
    "move_arm_to_pose": "Replier le bras (stow) ou revenir à la position home.",
    "open_gripper": "Ouvrir les doigts.",
    "close_gripper": "Fermer les doigts par contact.",
    "stop": "Interrompre le mouvement.",
}
MIN_LEVEL = {"get_depth_at_pixel": "B", "get_point_in_robot_frame": "C", "get_lidar": "C"}


def catalog(level: Level) -> list[Data]:
    if level not in ("A", "B", "C"):
        raise ValueError("Niveau non pris en charge")
    return [
        dict(
            name=name,
            description=DESCRIPTIONS[name],
            parameters={
                "type": "object",
                "properties": deepcopy(args),
                "required": list(args),
                "additionalProperties": False,
            },
        )
        for name, args in PARAMS.items()
        if MIN_LEVEL.get(name, "A") <= level
    ]


def validate(name: str, args: Data, level: Level) -> None:
    if name not in {t["name"] for t in catalog(level)}:
        raise ValueError("Outil inconnu ou indisponible à ce niveau")
    expected = PARAMS[name]
    if not isinstance(args, dict) or args.keys() != expected.keys():
        raise ValueError(f"Champs requis : {list(expected)}")
    for key, spec in expected.items():
        val = args[key]
        match spec["type"]:
            case "string":
                ok = val in spec["enum"]
            case "array":
                ok = (
                    isinstance(val, list)
                    and len(val) == 4
                    and all(type(v) in (float, int) and -1 <= v <= 1 for v in val)
                    and abs(sum(v * v for v in val) - 1) < 1e-4
                )
            case _:
                types = (int,) if spec["type"] == "integer" else (int, float)
                ok = type(val) in types and spec["minimum"] <= val <= spec["maximum"]
        if not ok:
            raise ValueError(f"Valeur invalide pour {key}")
