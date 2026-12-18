"""Run one acceptance test per fresh Kit process. No client or paid API required."""

import argparse
import json
from math import dist

from robobench.isaac import Simulator


def check(scene: str) -> None:
    sim = Simulator(scene, seed=12, headless=True)
    try:

        def command(name: str, **args: object) -> dict:
            return sim.execute(name, args, lambda: False)

        print(json.dumps(sim.rig.verify()))
        before = sim.snapshot()
        for _ in range(120):
            sim.step()
        if dist(sim.snapshot()["robot"], before["robot"]) > 0.03:
            raise RuntimeError("Dérive excessive au repos")
        for camera in ("mast", "wrist"):
            result = command("observe", camera=camera)
            if result["width"] != 640 or result["height"] != 480:
                raise RuntimeError("Dimensions RGB incorrectes")
            command("get_point_in_robot_frame", camera=camera, u=320, v=240)
        if scene == "fixed":

            def goto(y: float, z: float) -> None:
                command(
                    "move_arm", x=0.5, y=y, z=z, orientation=[0.0, 0.0, 1.0, 0.0], frame="robot"
                )

            command("open_gripper")
            goto(0.0, 0.28)
            goto(0.0, 0.025)
            command("close_gripper")
            goto(0.0, 0.28)
            lifted = sim.snapshot()
            if "red1" not in lifted["contacts"] or lifted["objects"]["red1"][2] < 0.15:
                raise RuntimeError("Levée sans contact ou insuffisante")
            goto(0.5, 0.28)
            goto(0.5, 0.05)
            command("open_gripper")
            goto(0.5, 0.28)
            if dist(sim.snapshot()["objects"]["red1"], [0.5, 0.5, 0.025]) > 0.05:
                raise RuntimeError("Échec du dépôt")
        else:
            scan = command("get_lidar")
            if len(scan["ranges"]) != 180 or min(scan["ranges"]) >= scan["max_range"]:
                raise RuntimeError("Balayage LiDAR invalide")
            command("move_forward", distance=0.4)
            x, y, _ = sim.snapshot()["robot"]
            if dist([x, y], [0.4, 0]) > 0.08:
                raise RuntimeError("Glissement ou dérive excessifs")
            command("rotate", angle=0.6)
            if abs(sim.snapshot()["robot"][2] - 0.6) > 0.2:
                raise RuntimeError("Rotation hors tolérance")
        if sim.snapshot()["collisions"]:
            raise RuntimeError("Contact inattendu détecté")
        print(f"ROBObench physics PASS {scene}", flush=True)
    finally:
        sim.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("scene", choices=["fixed", "navigation"])
    check(parser.parse_args().scene)
