"""Make a local slideshow of the actual camera observations recorded by RoboBench."""

import argparse
import json
import math
import shutil
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont, ImageOps

from .film_io import encoder, jobs, render_stage, reserve

ACTIONS = {
    "get_depth_at_pixel": "Mesure de profondeur",
    "get_point_in_robot_frame": "Mesure 3D",
    "get_lidar": "Balayage LiDAR",
    "get_odometry": "Odométrie",
    "get_robot_state": "État du robot",
    "move_forward": "Avancer",
    "move_backward": "Reculer",
    "rotate": "Tourner",
    "move_arm": "Déplacer le bras",
    "move_arm_to_pose": "Changer de posture",
    "open_gripper": "Ouvrir la pince",
    "close_gripper": "Fermer la pince",
    "stop": "Arrêter",
    "observe": "Observation",
}
CAMERAS = {"mast": "Mât", "wrist": "Poignet"}


@dataclass(frozen=True)
class Observation:
    image: Path
    camera: str
    time: float
    index: int
    commands: list[tuple[float, str]]


def observations(folder: Path) -> list[Observation]:
    frames = []
    commands: list[tuple[float, str]] = []
    previous = -1.0
    with (folder / "tools.jsonl").open(encoding="utf-8") as file:
        for line in file:
            item = json.loads(line)
            t = float(item["sim_time"])
            if not math.isfinite(t) or t < max(0, previous):
                raise ValueError("Horodatage simulé invalide")
            previous = t
            name, result = item["name"], item["result"]
            if name == "observe" and "image" in result:
                index = int(item["index"])
                image = folder / f"frame-{index:05d}.png"
                if result["image"] != image.name or image.resolve().parent != folder.resolve():
                    raise ValueError("Chemin de capture invalide")
                if not image.is_file():
                    raise FileNotFoundError(image)
                camera = CAMERAS[item["arguments"]["camera"]]
                frames.append(Observation(image, camera, t, index, commands))
                commands = []
            else:
                label = ACTIONS.get(name, "Autre commande")
                commands.append((t, label + (" · erreur" if "error" in result else "")))
    if not frames:
        raise ValueError("Aucune observation PNG dans cet essai")
    return frames


@lru_cache
def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for family in (
        ("segoeuib.ttf", "DejaVuSans-Bold.ttf") if bold else ("segoeui.ttf", "DejaVuSans.ttf")
    ):
        try:
            return ImageFont.truetype(family, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def stamp(t: float) -> str:
    return f"{t:.2f} s".replace(".", ",")


def slide(frame: Observation, n: int, total: int, info: dict[str, Any]) -> Image.Image:
    canvas = Image.new("RGB", (1280, 720), "#0d1924")
    with Image.open(frame.image, formats=["PNG"]) as source:
        picture = ImageOps.contain(source, (800, 600))
        canvas.paste(picture, (24 + (800 - picture.width) // 2, 72 + (600 - picture.height) // 2))
    draw = ImageDraw.Draw(canvas)
    accent, white, muted = "#63e2c6", "#f2f6fa", "#a6bbc9"

    def text(x: int, y: int, value: str, size: int, color: str = white, bold: bool = False) -> None:
        draw.text((x, y), value, font=font(size, bold), fill=color, anchor="lm")

    text(24, 34, "RoboBench", 27, accent, True)
    fields = [
        f"Mission {info['mission']}" if "mission" in info else "Observations",
        info.get("model"),
        info.get("engine"),
        f"Niveau {info['level']}" if "level" in info else "",
        f"Graine {info['seed']}" if "seed" in info else "",
    ]
    title = "   /   ".join(" ".join(str(f).split())[:36] for f in fields if f)
    while draw.textlength(title, font=font(21)) > 850:
        title = title[:-2].rstrip() + "…"
    text(210, 35, title, 21)
    text(1112, 35, f"Vue {n} / {total}", 21, accent, True)
    text(858, 87, f"CAMÉRA  ·  {frame.camera.upper()}", 18, accent, True)
    text(856, 138, stamp(frame.time), 46, white, True)
    text(858, 187, f"Temps simulé   /   Appel {frame.index}", 20, muted)
    draw.line((858, 221, 1250, 221), fill="#375162", width=2)
    text(858, 252, "Appels avant cette vue", 23, white, True)
    rows = frame.commands
    if not rows:
        text(858, 301, "Aucun autre appel", 20, muted)
    if len(rows) > 9:
        text(858, 294, f"+ {len(rows) - 8} appels précédents", 19, muted)
        rows = rows[-8:]
    y = 334 if len(frame.commands) > 9 else 299
    for t, label in rows:
        text(858, y, stamp(t), 18, muted)
        text(972, y, label, 18)
        y += 41
    text(
        24, 694, "Observations fixes   ·   4 s par vue   ·   Aucun mouvement reconstitué", 17, muted
    )
    draw.rectangle((858, 689, 1250, 694), fill="#304657")
    draw.rectangle((858, 689, 858 + round(392 * n / total), 694), fill=accent)
    return canvas


def destination(out: Path) -> Path:
    target = out.expanduser().resolve()
    if (
        target.suffix.lower() != ".mp4"
        or target.anchor.startswith(("//", "\\\\"))
        or ":" in out.as_posix()[len(out.drive) :]
    ):
        raise ValueError("Choisir un fichier MP4 local")
    if any(
        (p / ".git").exists() or (p / "src" / "robobench" / "video.py").is_file()
        for p in target.parents
    ):
        raise ValueError("La sortie doit rester hors du dépôt")
    if target.exists():
        raise FileExistsError(target)
    return target


def export(folder: Path, out: Path) -> Path:
    with reserve("render", jobs()):
        return _export(folder, out)


def _export(folder: Path, out: Path) -> Path:
    target = destination(out)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("Installer FFmpeg avec libx264 et vérifier le PATH")
    frames = observations(folder)
    result = folder / "result.json"
    info = json.loads(result.read_text(encoding="utf-8")) if result.exists() else {}
    target.parent.mkdir(parents=True, exist_ok=True)
    with render_stage(target.parent) as temp:
        path = temp / "render.mp4"
        cmd = [
            ffmpeg,
            "-v",
            "error",
            "-nostdin",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1280x720",
            "-framerate",
            "1/4",
            "-i",
            "pipe:0",
            "-an",
            "-vf",
            "fps=12",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(path),
        ]
        with encoder(cmd) as pipe:
            for i, frame in enumerate(frames, 1):
                if pipe.write(slide(frame, i, len(frames), info).tobytes()) != 1280 * 720 * 3:
                    raise OSError("Trame incomplète")
        with path.open("rb") as src, target.open("xb") as dst:
            shutil.copyfileobj(src, dst)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="Assembler les captures PNG locales en vidéo.")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(export(args.folder, args.out))
    except (
        OSError,
        ValueError,
        RuntimeError,
        KeyError,
        TypeError,
        subprocess.SubprocessError,
    ) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
