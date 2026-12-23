"""Explicit media selection. Never traverse the private runs directory for web assets."""

import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from robobench.v43.catalog import details

REPORTS = Path("reports")
FIRST, LAST = 30, 45
STRIDE = 12  # 100 simulation samples per second, 25 video frames per second, speed 3.
V4 = (20, 21, 25, 26, 28)
OLD = {
    20: "Espacement des plants",
    21: "Dévracage de pièces",
    22: "Service du café",
    25: "Préparation de commandes",
    26: "Palette de livraison",
    28: "Fabrication de supports",
}
START = {
    7: 0.68,
    20: 0.26,
    21: 0.3,
    22: 0.88,
    23: 0.17,
    24: 0.22,
    25: 0.35,
    26: 0.77,
    27: 0.1,
    28: 0.55,
    29: 0.84,
}


def read(path: Path) -> Any:
    return json.loads(path.read_bytes())


def digest(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def movie(
    out: Path, source: Path, key: str, n: int, version: str, label: str, expected: str | None = None
) -> dict[str, Any]:
    if not source.is_file():
        raise FileNotFoundError(source)
    sha = digest(source)
    if expected and sha != expected:
        raise ValueError(f"Film non conforme {source.name}")
    file = out / "media" / f"{key}-{sha[:12]}.mp4"
    poster = out / "assets" / (file.stem + ".jpg")
    if not file.exists() or digest(file) != sha:
        shutil.copyfile(source, file)
    duration = float(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "csv=p=0",
                str(file),
            ]
        )
    )
    if not poster.exists():
        # Show the actual crossing, the finished table and the completed wall.
        sample = {
            "ref5-30": 3.1,
            "ref5-31": 3.3,
            "ref5-32": 18.3,
            "ref5-33": 9.7,
            "ref5-34": 7.7,
            "ref43-1": 1.0,
            "ref43-2": 4.8,
            "ref43-24": 4.1,
            "ref43-22": duration - 1,
            "ref43-29": duration - 1,
        }
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                str(sample.get(key, duration * START.get(n, 0.33))),
                "-i",
                str(file),
                "-frames:v",
                "1",
                "-vf",
                "crop=iw*2/3:ih*2/3:0:ih*0.095,scale=800:450",
                "-q:v",
                "2",
                str(poster),
            ],
            check=True,
        )
    return dict(
        src="media/" + file.name,
        cover="assets/" + poster.name,
        version=version,
        label=label,
        duration=round(duration),
        sha=sha,
    )


def inventory(out: Path, library: Path) -> dict[str, Any]:
    for child in ("assets", "media"):
        (out / child).mkdir(parents=True, exist_ok=True)
    clips = {}
    pilot = REPORTS / "weeding-30"
    if (pilot / "30-film.json").exists():
        from robobench.v5 import WEEDING
        from robobench.v5.record import fingerprint

        receipt = read(pilot / "30-film.json")
        trace = read(pilot / "30.json")
        required = dict(
            mission=30,
            controller="reference",
            engine="mujoco",
            protocol="v5-dev",
            success=True,
            prompt=WEEDING.prompt,
            frequency=100,
            scene_sha256=fingerprint(42),
        )
        if (
            not required.items() <= receipt.items()
            or not required.items() <= trace.items()
            or trace["seed"] != 42
            or receipt["poses_sha256"] != trace["poses_sha256"]
            or receipt["speed"] != 3
            or receipt["views"] != ["exterior", "mast", "wrist"]
        ):
            raise ValueError("Référence de désherbage incompatible")
        clips["ref5-30"] = movie(
            out, pilot / "30-desherbage-x3.mp4", "ref5-30", 30, "v5-dev", "×3", receipt["sha256"]
        )
    course = REPORTS / "course51-web"
    if course.exists():
        for n in range(31, 35):
            course_dir = course / str(n)
            belt = n == 34
            meta = read(course_dir / ("34.json" if belt else "course.json"))
            film = read(course_dir / ("34-film.json" if belt else "film.json"))
            verify_course(n, meta, film, digest(course_dir / ("34.npz" if belt else "course.npz")))
            if not belt and digest(course_dir / "trace.jsonl") != film["trace_sha256"]:
                raise ValueError(f"Trace incompatible pour la mission {n}")
            key = f"ref5-{n}"
            source = course_dir / ("34-tri-x3.mp4" if belt else f"{n}-x3.mp4")
            clips[key] = movie(out, source, key, n, "v5.1-dev", "×3", film["sha256"])
    current = REPORTS / "films43-web"
    if any(current.glob("*.json")):
        for n in range(1, 30):
            receipt = read(current / f"{n}.json")
            verify_reference(n, receipt)
            key = f"ref43-{n}"
            clips[key] = movie(out, current / f"{n}.mp4", key, n, "v4.3", "×3", receipt["sha256"])
    for n in range(1, 30):
        path = library / "Revue-32" / f"{n:02}-reference.mp4"
        if path.exists():
            label = OLD.get(n, "") if n in V4 else ""
            clips[f"ref32-{n}"] = movie(out, path, f"ref32-{n}", n, "v3.2", label)
    for folder, version, numbers in [("v4", "v4", V4), ("v41-42", "v4.1", (28,))]:
        root = REPORTS / folder
        meta = root / "qualification-42" if folder == "v4" else root
        for n in numbers:
            film = root / "videos" / f"{n}-reference.mp4"
            if film.exists():
                receipt = read(meta / f"{n}-film.json")
                record = read(meta / f"{n}.json")
                if (
                    not record["success"]
                    or record["protocol"] != version
                    or receipt["scene"] != record["scene_sha256"]
                ):
                    raise ValueError(f"Référence incompatible {film}")
                key = f"ref{folder}-{n}"
                clips[key] = movie(
                    out, film, key, n, version, "×" + str(receipt["speed"]), receipt["video"]
                )
    visit = REPORTS / "croisement43-film" / "24-ceder-le-passage.mp4"
    if visit.exists():
        clips["visitor"] = movie(out, visit, "visitor", 24, "v4.3", "Extrait du croisement")
    for folder, numbers in [
        ("Astra-lot2-v31", (22, 24, 25, 26, 28)),
        ("Astra-pilote-v3", (20, 21, 27, 29)),
    ]:
        for n in numbers:
            for path in (library / folder).glob(f"{n}-*-astra.mp4"):
                clips[f"astra3-{n}"] = movie(out, path, f"astra3-{n}", n, "v3.1", OLD.get(n, ""))
    room = REPORTS / "astra-chambre-C42" / "Astra-Range-la-chambre-x3.mp4"
    if room.exists():
        clips["astra2-20"] = movie(out, room, "astra2-20", 20, "v2", "×3")
    for n in V4:
        root = REPORTS / "v4-astra"
        file = root / f"{n}-astra.mp4"
        if file.exists():
            clip = movie(
                out,
                file,
                f"astra4-{n}",
                n,
                "v4",
                "Actions ×3",
                read(root / f"{n}-receipt.json")["video"],
            )
            clips[f"astra4-{n}"] = clip
    return clips


def verify_course(n: int, meta: dict[str, Any], film: dict[str, Any], poses: str) -> None:
    from robobench import flexsort, softcourse
    from robobench.flexsort.record import fingerprint as belt_stamp
    from robobench.softcourse.record import fingerprint as grip_stamp

    belt = n == 34
    task = flexsort.MISSION if belt else softcourse.MISSIONS[n]
    version = flexsort.VERSION if belt else softcourse.VERSION
    common = dict(
        controller="reference",
        engine="mujoco",
        frequency=100,
        success=True,
        scene_sha256=belt_stamp(42) if belt else grip_stamp(n, 42),
        poses_sha256=poses,
    )
    trial = dict(common, mission=n, seed=42, prompt=task.prompt)
    trial["protocol" if belt else "version"] = version
    video = dict(common, views=["exterior", "mast", "wrist"], speed=3)
    if belt:
        video.update(mission=n, protocol=version, prompt=task.prompt)
    else:
        video.update(trace_sha256=meta["trace_sha256"])
    if (
        not trial.items() <= meta.items()
        or not video.items() <= film.items()
        or not film.get("sha256")
        or film.get("frames", 0) <= 0
    ):
        raise ValueError(f"Référence v5.1-dev incompatible pour la mission {n}")


def verify_reference(n: int, receipt: dict[str, Any]) -> None:
    config = details(n, 42, "mujoco", "v4.3")[1]
    required = dict(mission=n, **config, views=["exterior", "mast", "wrist"], speed=3, seed=42)
    ticks = receipt["sim_ticks"]
    if (
        any(receipt.get(k) != v for k, v in required.items())
        or ticks <= 0
        or receipt["frames"] != (ticks + STRIDE - 1) // STRIDE + 1 + FIRST + LAST
    ):
        raise ValueError(f"Référence v4.3 incompatible pour la mission {n}")
