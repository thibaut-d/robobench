"""Reproducible, scripted pick and place. Records rendered simulation frames, no model."""

import base64
import io
import math
from pathlib import Path

from PIL import Image

from robobench.api import Data, Robot
from robobench.journal import append, save

from .simulation import Simulator


class Recorder(Simulator):
    def __init__(self, folder: Path, headless: bool):
        self.frames: list[Image.Image] = []
        self.folder = folder
        self.recording = False
        super().__init__("fixed", 0, headless)
        self.recording = True
        self.next_frame = self.d.time

    def step(self) -> None:
        super().step()
        if self.recording and self.d.time >= self.next_frame:
            self.next_frame += 0.1
            self.capture()
            append(self.folder / "truth.jsonl", **self.snapshot())

    def capture(self, label: str | None = None) -> None:
        data = base64.b64decode(self.sensors.observe("overview")["image"])
        if label:
            (self.folder / f"{label}.png").write_bytes(data)
        else:
            with Image.open(io.BytesIO(data)) as frame:
                self.frames.append(frame.convert("P", palette=Image.Palette.ADAPTIVE, colors=128))

    def call(self, name: str, args: Data) -> Data:
        result = self.execute(name, args, lambda: False)
        append(
            self.folder / "commands.jsonl",
            time=self.d.time,
            name=name,
            arguments=args,
            result=result,
        )
        return result


def run(folder: Path, headless: bool) -> None:
    sim = Recorder(folder, headless)
    robot = Robot(sim)

    def go(y: float, z: float) -> None:
        robot.move_arm(0.50, y, z, [0, 0, 1, 0], "robot")

    try:
        sim.capture("start")
        robot.open_gripper()
        go(0, 0.225)
        go(0, 0.025)
        robot.close_gripper()
        go(0, 0.225)
        for _ in range(100):
            sim.step()
            snap = sim.snapshot()
            if "red1" not in snap["bilateral"] or snap["objects"]["red1"][2] < 0.20:
                raise RuntimeError("Échec du maintien bilatéral du cube")
        sim.capture("lift")
        go(0.22, 0.225)
        go(0.22, 0.035)
        robot.open_gripper()
        go(0.22, 0.225)
        sim.capture("release")
        final = sim.snapshot()
        error = math.dist(final["objects"]["red1"], [0.50, 0.22, 0.025])
        ok = not final["contacts"] and not final["collisions"] and error < 0.01
        summary = dict(
            engine="mujoco",
            gripper="2F-85",
            control="scripted",
            success=ok,
            hold_seconds=1.0,
            height_m=snap["objects"]["red1"][2],
            error_m=error,
            final=final,
        )
        save(folder / "demo.json", summary)
        first, *rest = sim.frames
        first.save(
            folder / "pick-place.gif", save_all=True, append_images=rest, duration=100, loop=0
        )
        if not ok:
            raise RuntimeError("Échec du dépôt")
        print(f"Prise bilatérale maintenue 1 s, erreur de dépôt {error * 1000:.2f} mm.")
    finally:
        sim.close()
