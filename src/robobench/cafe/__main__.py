"""One deterministic physical qualification with a synchronised trajectory."""

import argparse
import json
from contextlib import closing
from pathlib import Path

import numpy as np

from robobench.cafe import scene
from robobench.cafe.runtime import Cafe


def run(out: Path, seed: int = 42) -> None:
    out.mkdir(exist_ok=False, parents=True)
    with closing(Cafe(seed)) as rig, (out / "actions.jsonl").open("w", encoding="utf-8") as log:

        def record(entry: dict[str, object]) -> None:
            log.write(json.dumps(entry, ensure_ascii=False) + "\n")
            if entry["name"] == "open_gripper" or "error" in entry:
                log.flush()
                print(
                    rig.stages[-1]["item"],
                    entry["name"],
                    round(rig.elapsed, 2),
                    rig.collisions,
                    flush=True,
                )

        rig.action_log = record
        rig.hit_log = print
        try:
            rig.service(list(scene.ITEMS))
        finally:
            np.save(out / "poses.npy", np.asarray(rig.record))
            data = rig.trace()
            (out / "trace.json").write_text(
                json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        from .judge import evaluate

        result = evaluate(out)
        print(result)
        if not result["success"]:
            raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--seed", type=int, choices=(42, 43), default=42)
    args = parser.parse_args()
    run(args.out, args.seed)
