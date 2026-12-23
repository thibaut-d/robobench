"""Operator-only reference runs. No provider, API or model invocation."""

import argparse
import base64
import json
import time
import traceback
from pathlib import Path
from typing import Any

from robobench.launch import hardware
from robobench.protocol32 import SCENE
from robobench.v43.catalog import details

from .catalog import MODULES


def dump(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, default=lambda v: v.tolist())


def run(
    number: int, seed: int, out: Path, images: bool = False, version: str = "v3"
) -> dict[str, Any]:
    if version in ("v4", "v4.1", "v4.2", "v4.3"):
        from robobench.v4 import record

        if number in record.MODULES:
            return record.run(number, seed, out, images, version)
    from robobench.cafe import scene
    from robobench.cafe.runtime import Cafe
    from robobench.v43 import visitor

    from .runtime import Rig

    out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    task, meta = details(number, seed, "mujoco", version)
    report: dict[str, Any] = dict(
        mission=number,
        seed=seed,
        controller="reference",
        success=False,
        **hardware("mujoco"),
        **meta,
        prompt=task.prompt,
    )
    r = None
    with (
        (out / f"{number}-actions.jsonl").open("w", encoding="utf-8") as log,
        (out / f"{number}-trace.jsonl").open("w", encoding="utf-8") as trace,
        (out / f"{number}-hits.jsonl").open("w", encoding="utf-8") as hits,
    ):

        def action(entry: dict[str, Any]) -> None:
            if "image" in entry:
                filename = f"{number}-view-{entry['index']}.png"
                (out / filename).write_bytes(base64.b64decode(entry["image"]))
                entry["image"] = filename
            print(dump(entry), file=log, flush=True)

        try:
            r = (
                Cafe(seed)
                if task.scene == SCENE
                else visitor.for_protocol(version)(number, seed)
                if version in ("v4.2", "v4.3") and number in (24, 27, 29)
                else Rig(number, seed)
            )
            r.action_log = action
            r.hit_log = lambda x: print(dump(x), file=hits)
            r.sample_log = lambda x: print(dump(x), file=trace)
            r.sample_log(r.snapshot())
            if images:
                preview(r, out, "start")
                if isinstance(r, Cafe):
                    from robobench.cafe.brief import briefing

                    (out / "22-target.png").write_bytes(base64.b64decode(briefing()["image"]))
            if isinstance(r, Cafe):
                r.service(list(scene.ITEMS))
            elif version == "v4.3" and number == 24:
                assert isinstance(r, visitor.Rig)
                visitor.reference(r)
                r.wait(2.15)
            else:
                r.task.reference(r)
                r.wait(5.15 if number == 29 else 2.15)
            report.update(r.verdict())
            if report.get("invalid"):
                report["success"] = None
            if images:
                preview(r, out, "end")
            if number == 25:
                report["missing"] = r.extra.get("missing")
        except Exception as exc:
            report.update(success=False, error=str(exc) or type(exc).__name__)
            traceback.print_exc()
        finally:
            if r:
                report.update(
                    sim_seconds=r.elapsed,
                    actions=r.actions,
                    collisions=r.collisions,
                    last_hit=r.last_hit,
                    grasped=sorted(r.grasped),
                    lifts=r.lifts,
                    final=r.snapshot(),
                    failure=r.failed,
                )
                r.close()
    report["wall_seconds"] = time.monotonic() - t0
    (out / f"{number}.json").write_text(dump(report), encoding="utf8")
    print(dump({key: v for key, v in report.items() if key != "final"}), flush=True)
    return report


def preview(r: Any, out: Path, phase: str) -> None:
    """Diagnostic rendering, outside of the robotic observation channel."""
    import mujoco as mj
    from PIL import Image

    with mj.Renderer(r.m, height=480, width=640) as renderer:
        for camera in ("mast", "overview"):
            renderer.update_scene(r.d, camera=camera, scene_option=r.sensors.options)
            Image.fromarray(renderer.render()).save(out / f"{r.number}-{phase}-{camera}.png")
        if r.number == 29 and phase == "end":
            angle = mj.MjvCamera()
            angle.lookat[:] = (0.70, 0, 0.42)
            angle.azimuth = 72
            angle.elevation = -12
            angle.distance = 0.66
            renderer.update_scene(r.d, camera=angle, scene_option=r.sensors.options)
            Image.fromarray(renderer.render()).save(out / "29-wall.png")


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--version",
        choices=("v3", "v3.2", "v4", "v4.1", "v4.2", "v4.3", "v5-dev", "v5.1-dev"),
        default="v3",
    )
    parser.add_argument(
        "--mission", type=int, choices=[*MODULES, 30, 31, 32, 33, 34], nargs="+", default=None
    )
    parser.add_argument("--seed", type=int, choices=(42, 43), default=42)
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--images", action="store_true", help="Vues de contrôle avant et après le parcours"
    )


def launch(args: argparse.Namespace) -> None:
    from robobench.launch import directory
    from robobench.v4.catalog import MODULES as NEW

    from .report import write

    if args.version == "v5.1-dev":
        from robobench.softcourse.launch import launch as course

        course(args)
        return
    if args.version == "v5-dev":
        from robobench.sorting.record import run as sorting
        from robobench.v5.record import run as weeding

        if args.mission not in (None, [30], [31]) or args.mission == [31] and args.seed != 42:
            raise SystemExit(
                "Choisir une mission v5-dev, 30 ou 31 (tri avec graine 42 uniquement)."
            )
        out = args.out or directory(Path("reports") / args.version)
        print(out.resolve(), flush=True)
        pilot = sorting if args.mission == [31] else weeding
        if not pilot(args.seed, out, args.images)["success"]:
            raise SystemExit(1)
        return
    if {30, 31, 32, 33, 34}.intersection(args.mission or []):
        raise SystemExit("Choisir --version v5.1-dev ou v5-dev (pilote 30 et 31).")

    if args.mission is None:
        args.mission = list(NEW if args.version in ("v4", "v4.1") else MODULES)
    out = args.out or directory(Path("reports") / args.version)
    if len(set(args.mission)) != len(args.mission) or (out.exists() and any(out.iterdir())):
        raise SystemExit(
            "Rapport déjà présent ou mission répétée. Choisir une nouvelle destination."
        )
    print(out.resolve(), flush=True)
    reports = [run(i, args.seed, out, args.images, args.version) for i in args.mission]
    write(out, reports)
    if not all(r["success"] for r in reports):
        raise SystemExit(1)


def main() -> None:
    parser = argparse.ArgumentParser()
    configure(parser)
    launch(parser.parse_args())


if __name__ == "__main__":
    main()
