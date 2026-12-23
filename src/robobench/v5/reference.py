"""Privileged operator sequence for the local weeding pilot."""

import math

from robobench.v42.evidence import observation

from .field import GRIP, STATIONS, WEEDS
from .runtime import Rig


def reference(r: Rig) -> None:
    bot = r.robot
    for station, target in enumerate(STATIONS):
        if station:
            r.extra["caption"] = "Déplacement dans l’allée"
            r.face(math.pi / 2)
            bot.move_forward(target - r.snapshot()["robot"][1])
            r.face(0.0)
        r.extra["caption"] = "Inspection des deux rangs"
        bot.observe("mast")
        r.extra.setdefault("views", []).append(observation(r, "mast", None))
        for j in range(2):
            k = WEEDS[2 * station + j]
            x, y, _ = r.initial[k]
            r.extra["caption"] = "Approche · rang " + ("éloigné" if j else "proche")
            r.move(x, y, 1.0)
            bot.observe("wrist")
            r.extra["views"].append(observation(r, "wrist", None))
            r.move(x, y, r.initial[k][2] + GRIP)
            r.extra["caption"] = "Prise de la tige et extraction de la racine"
            bot.close_gripper()
            r.move(x, y, 1.0)
            if k not in r.extracted or r.snapshot()["bilateral"] != [k]:
                raise RuntimeError(f"Extraction manquée {k}")
            r.extra["caption"] = "Dépose dans le panier embarqué"
            u, v = 0.54 + 0.12 * j, -0.34 - 0.1 * station
            for z in [1.0, 0.638]:
                bot.move_arm(u, v, z, [0.0, 0.0, 1.0, 0.0], "robot")
            bot.open_gripper()
            bot.move_arm(u, v, 1.0, [0.0, 0.0, 1.0, 0.0], "robot")
            print(k, r.frames, r.verdict()["collected"], r.damage, r.collisions, flush=True)
        r.extra["caption"] = "Repli du bras"
        bot.move_arm_to_pose("stow")
    r.wait(2.0)
