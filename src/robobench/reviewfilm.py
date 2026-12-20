"""Monter les trajectoires locales de la revue v3.2 sans rejouer les simulations."""

import argparse
import hashlib
import json
import os
import subprocess
from collections.abc import Sequence
from itertools import chain
from pathlib import Path
from typing import TYPE_CHECKING

from .api import Data
from .film_io import (
    cleanup_renders,
    encoder,
    filters,
    jobs,
    render_session,
    render_stage,
    reserve,
    validate,
)

if TYPE_CHECKING:
    from .review_poses import Rows

SOURCE = Path("reports/revue32")
DESTINATION = Path("../RoboBench-videos/Revue-32")
# Bump when the storyboard, sampling or encoding settings change.
FORMAT = "revue-v3.2-1"
FIRST, LAST = 78, 80


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _command(tmp: Path, nv: bool) -> list[str]:
    codec = (
        "h264_nvenc -preset p2 -rc vbr -cq 18 -b:v 0"
        if nv
        else "libx264 -preset superfast -threads 3 -crf 18"
    )
    # Clone after RGB conversion. The first and last samples appear 78 and 80 times.
    return [
        "ffmpeg",
        "-filter_threads",
        "2",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-s",
        "1920x1080",
        "-pix_fmt",
        "rgb24",
        "-framerate",
        "25",
        "-i",
        "-",
        "-vf",
        filters(FIRST, LAST),
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-an",
        "-vcodec",
        *codec.split(),
        "-g",
        "50",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(tmp),
    ]


def _steps(last: int, speed: int) -> Sequence[int]:
    return range(0, last, 4 * speed)


def _write(
    n: int,
    meta: Data,
    q: "Rows",
    lights: "Rows | None",
    speed: int,
    steps: Sequence[int],
    tmp: Path,
    nv: bool,
    check: bool,
) -> None:
    from .review_frames import frames, plan

    last = q.shape[0] - 1
    with frames(n, meta, q, lights, speed) as make:
        if check:
            plan(make, last, tmp)
            return
        print("encode", n, last, speed, flush=True)
        with encoder(_command(tmp, nv)) as pipe:
            for j, i in enumerate(chain(steps, (last,))):
                frame = memoryview(make(i)).cast("B")
                if pipe.write(frame) != frame.nbytes:
                    raise OSError("Trame incomplète")
                if j % 300 == 0:
                    print(n, i, "/", last, flush=True)


def _known(file: Path, stamp: Path, inputs: Data) -> bool:
    if not file.is_file() or not stamp.is_file():
        return False
    try:
        record = json.loads(stamp.read_bytes())
    except ValueError:
        return False
    return record == dict(inputs, sha256=_digest(file))


def _legacy(file: Path, frames: int, sources: tuple[Path, Path]) -> bool:
    # Old exports have no receipt. Require a complete decode and matching timeline.
    if not file.is_file() or any(p.stat().st_mtime_ns > file.stat().st_mtime_ns for p in sources):
        return False
    try:
        validate(file, frames)
    except (ValueError, subprocess.CalledProcessError):
        return False
    return True


def _produce(
    n: int,
    meta: Data,
    sources: tuple[Path, Path],
    file: Path,
    tmp: Path,
    check: bool,
    legacy: bool,
    nv: bool,
) -> Path:
    from .review_poses import trajectory

    with trajectory(sources[1], meta["labels"]) as (q, lights):
        last = q.shape[0] - 1
        speed = 1 if last < 1700 else 2 if last < 5400 else 3
        steps = _steps(last, speed)
        count = len(steps) - 1 + FIRST + LAST
        if legacy and _legacy(file, count, sources):
            return file
        _write(n, meta, q, lights, speed, steps, tmp, nv, check)
    if not check:
        validate(tmp, count)
    return tmp


def render(
    n: int,
    check: bool = False,
    *,
    source: Path = SOURCE,
    dest: Path = DESTINATION,
    nv: bool = False,
    limit: int | None = None,
) -> Path:
    """Serialize a scene across sessions, then recheck the result before opening the NPZ."""
    if n not in range(1, 30) or n in (22, 27):
        raise ValueError(f"Scène {n} hors du montage de revue")
    metadata, archive = source / f"{n}.json", source / f"{n}.npz"
    file = source / f"plan{n}.jpg" if check else dest / f"{n:02}-reference.mp4"
    stamp = file.with_suffix(".mp4.json")
    with reserve(f"scene-{n}"):
        raw = metadata.read_bytes()
        meta = json.loads(raw)
        if meta["verdict"]["success"] is not True:
            raise ValueError(f"Référence {n} non validée")
        inputs = dict(
            format=FORMAT,
            scene=n,
            nv=nv,
            metadata=hashlib.sha256(raw).hexdigest(),
            poses=_digest(archive),
        )
        if not check and _known(file, stamp, inputs):
            cleanup_renders(file.parent)
            print("validé", n, flush=True)
            return file

        file.parent.mkdir(parents=True, exist_ok=True)
        with (
            reserve("render", jobs() if limit is None else limit),
            render_stage(file.parent) as temp,
        ):
            result = _produce(
                n,
                meta,
                (metadata, archive),
                file,
                temp / ("plan.jpg" if check else "render.mp4"),
                check=check,
                legacy=not check and not stamp.exists(),
                nv=nv,
            )
            if _digest(archive) != inputs["poses"] or metadata.read_bytes() != raw:
                raise ValueError("Trajectoire modifiée pendant le montage")
            receipt = temp / "receipt.json"
            if not check:
                receipt.write_text(json.dumps(dict(inputs, sha256=_digest(result))))
            if result != file:
                result.replace(file)
            if not check:
                receipt.replace(stamp)
            print("validé" if result == file else "créé", file, flush=True)
            return file


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("go", "check", "nv", "gonv"))
    parser.add_argument("scenes", nargs="+", type=int, choices=range(1, 30), metavar="N")
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--dest", type=Path, default=DESTINATION)
    parser.add_argument("--jobs", type=int, help="Plafond partagé entre processus (défaut 1)")
    args = parser.parse_args()
    limit = args.jobs if args.jobs is not None else jobs()
    if limit < 1:
        parser.error("--jobs doit être positif")
    # Only the offline command changes the default, before importing NumPy or MuJoCo.
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    with render_session(limit):
        for n in dict.fromkeys(args.scenes):
            if n in (22, 27):
                print("montage dédié", n)
            elif not (args.source / f"{n}.json").is_file():
                print("absent", n)
            else:
                render(
                    n,
                    args.mode == "check",
                    source=args.source,
                    dest=args.dest,
                    nv="nv" in args.mode,
                    limit=limit,
                )


if __name__ == "__main__":
    main()
