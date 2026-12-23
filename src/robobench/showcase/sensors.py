"""Reproduce the teaching example using only the public robot API."""

import base64
import json
from contextlib import closing
from pathlib import Path
from typing import Any

from robobench.api import Robot
from robobench.mj import Simulator

TARGETS = (
    ("Cube rouge", 319, 286),
    ("Cube vert", 255, 272),
    ("Cube bleu", 391, 282),
    ("Table", 425, 318),
    ("Mur", 535, 181),
)


def capture(dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    with closing(Simulator("room", 123, True)) as sim:

        class Direct:
            def call(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
                return sim.execute(name, args, lambda: False)

        robot = Robot(Direct(), "C")
        robot.move_forward(0.65)
        frame = robot.observe("mast")
        samples = []
        for label, u, v in TARGETS:
            depth = robot.get_depth_at_pixel("mast", u, v)["depth"]
            point = robot.get_point_in_robot_frame("mast", u, v)["point"]
            samples.append(dict(label=label, u=u, v=v, depth=depth, point=point))
        demo = dict(samples=samples, lidar=robot.get_lidar())
        (dest / "mast.png").write_bytes(base64.b64decode(frame["image"]))
        (dest / "sensors.json").write_text(json.dumps(demo, ensure_ascii=False), "utf8")


if __name__ == "__main__":
    capture(Path("reports/site-sensors"))
