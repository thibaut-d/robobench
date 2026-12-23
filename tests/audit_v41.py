"""Manual diagnostics on real MuJoCo states. No model, registry or campaign."""

import argparse
import base64
import io
import json
import math
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from robobench.api import Data
from robobench.mj import Simulator
from robobench.native import Trial
from robobench.science import evaluate
from robobench.science.archive import protocol_id
from robobench.v3.__main__ import dump
from robobench.v3.runtime import Rig as BedroomRig
from robobench.v4.record import reference
from robobench.v41 import grading
from robobench.v41.catalog import CATALOG
from robobench.v42 import advanced, early
from robobench.v42 import grading as grading42
from robobench.v42.cells import Rig
from robobench.worker import Trace, create


class Checkpoint(Exception):
    """End the script between commands, leaving all bodies where physics put them."""


def partial(n: int, version: str) -> Data:
    with closing(Rig(n, 42, version=version)) as r:

        def watch(action: Data) -> None:
            if "error" in action or r.contacts or r.collisions:
                return
            if n == 25 and r.verdict()["packed"] == 6:
                raise Checkpoint
            if n == 26 and "braked" in r.extra:
                raise Checkpoint
            if n == 28 and len(r.extra["batches"]) == 2:
                raise Checkpoint

        r.action_log = watch
        try:
            reference(r)
        except Checkpoint:
            r.wait(2.15)
        else:
            raise RuntimeError("Checkpoint not reached")
        # Round-trip numpy scalars in the same way as the worker.
        metrics = json.loads(dump(r.verdict()))
        success = metrics.pop("success")
        assert not success and not r.collisions and not r.contacts
        card = (grading42 if version == "v4.2" else grading).grade(
            n, success, "finished", r.collisions, metrics
        )
        return dict(mission=n, time=r.elapsed, metrics=metrics, card=card)


def stop_counter(version: str) -> Data:
    with TemporaryDirectory() as tmp:
        trial = Trial(None, Path(tmp), 10, 42, "C", "audit", "none", "none", version=version)
        try:
            trial.call("begin", {})
            for _ in range(29):
                trial.stop()
        finally:
            trial.close()
        history = (trial.folder / "truth.jsonl").read_bytes().splitlines()
        first, last = json.loads(history[0]), json.loads(history[-1])
        return dict(
            mission=10,
            actions=trial.state["actions"],
            moved=last["moved"],
            displacement_m=math.dist(first["objects"]["red1"], last["objects"]["red1"]),
        )


def bedroom(version: str) -> Data:
    # Omit the reference's first image of the empty shelf. The remaining
    # privileged route still observes the shelf once before taking the tea.
    with closing((advanced.Rig if version == "v4.2" else BedroomRig)(24, 42)) as r:
        r.face(0.0)
        r.tidy(r.seed)
        r.wait(2.15)
        return dict(mission=24, time=r.elapsed, actions=r.actions, **json.loads(dump(r.verdict())))


def seeds() -> Data:
    """Compare initial RGB frames and object centres. This is not a full scene digest."""
    groups: dict[str, list[int]] = {}
    for n, task in CATALOG.items():
        groups.setdefault(task.scene, []).append(n)
    rows = []
    with TemporaryDirectory() as tmp:
        for scene, missions in groups.items():
            samples = []
            for seed in (42, 43):
                cfg = dict(engine="mujoco", experiment=True, headless=True, scene=scene, seed=seed)
                with closing(create(cfg, Trace(Path(tmp), cfg))) as r:
                    samples.append(
                        dict(
                            objects=dump(r.snapshot()["objects"]),
                            mast=r.execute("observe", {"camera": "mast"}, lambda: False)["image"],
                            wrist=r.execute("observe", {"camera": "wrist"}, lambda: False)["image"],
                        )
                    )
            a, b = samples
            rows.append(
                dict(scene=scene, missions=missions, identical=[k for k in a if a[k] == b[k]])
            )
    return dict(protocol=protocol_id("robobench-v4.1"), scenes=rows)


def drive(n: int, seed: int, version: str) -> Data:
    """Blind scripted actions, no use of truth to choose actions or the answer."""
    with closing(Simulator("room", seed, True)) as sim:
        history = [sim.snapshot()]
        sim.execute("move_forward", {"distance": 0.30 if n == 3 else 0.60}, lambda: False)
        history.append(sim.snapshot())
        if n == 3:
            sim.execute("move_backward", {"distance": 0.60}, lambda: False)
        for _ in range(7):
            for _ in range(10):
                sim.step()
            history.append(sim.snapshot())
        answer = dict(cubes=3, boites=1, bouteilles=1, tasses=1) if n == 3 else {}
        result = (early.evaluate if version == "v4.2" else evaluate)(
            n, answer, dict(history[-1], history=history[:-1], views=[])
        )
        return dict(mission=n, seed=seed, collisions=sim.collisions, **result)


def surface(seed: int, version: str) -> Data:
    """Test raw depth returns from two visible red pixels without correcting for radius."""
    with closing(Simulator("bench", seed, True)) as sim:
        image = sim.execute("observe", {"camera": "mast"}, lambda: False)["image"]
        with Image.open(io.BytesIO(base64.b64decode(image))) as frame:
            red, green, blue = np.asarray(frame, dtype=int).transpose(2, 0, 1)
        y, x = np.where((red > 90) & (red > 2 * green) & (red > 2 * blue))
        results = {}
        for key, row in (("mean", y.mean()), ("quarter", np.quantile(y, 0.25))):
            pixel = dict(camera="mast", u=round(x.mean()), v=round(row))
            xyz = sim.execute("get_point_in_robot_frame", pixel, lambda: False)["point"]
            results[key] = (early.evaluate if version == "v4.2" else evaluate)(
                5, dict(xyz=xyz), sim.snapshot()
            )
        return dict(mission=5, seed=seed, **results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("probe", choices=("seeds", "drive", "5", "10", "24", "25", "26", "28"))
    parser.add_argument("--version", choices=("v4.1", "v4.2"), default="v4.1")
    args = parser.parse_args()
    probe = args.probe
    if probe == "seeds":
        if args.version != "v4.1":
            parser.error("seeds est réservé à v4.1")
        print(json.dumps(seeds(), indent=2))
    elif probe == "5":
        for variant in (42, 43):
            print(json.dumps(surface(variant, args.version)))
    elif probe == "24":
        print(json.dumps(bedroom(args.version), allow_nan=False))
    elif probe == "drive":
        for mission in (3, 4):
            for variant in (42, 43):
                print(json.dumps(drive(mission, variant, args.version)))
    else:
        print(
            json.dumps(
                stop_counter(args.version) if probe == "10" else partial(int(probe), args.version),
                allow_nan=False,
            )
        )
