"""Synthetic camera logs for the private video exporter."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from PIL import Image

from robobench.video import destination, export, observations, slide


@pytest.fixture
def trial(tmp_path: Path) -> Path:
    folder = tmp_path / "trial"
    folder.mkdir()
    with (folder / "tools.jsonl").open("w", encoding="utf-8") as file:
        for i, name in enumerate(("observe", "move_arm", "observe"), 1):
            camera = "mast" if i == 1 else "wrist"
            result = {}
            if name == "observe":
                result["image"] = f"frame-{i:05d}.png"
                Image.new("RGB", (640, 480), "red" if i == 1 else "blue").save(
                    folder / result["image"]
                )
            file.write(
                json.dumps(
                    dict(
                        name=name,
                        index=i,
                        result=result,
                        arguments={"camera": camera},
                        sim_time=i * 1.25,
                    )
                )
                + "\n"
            )
    return folder


def test_observation_log(trial: Path) -> None:
    first, last = observations(trial)
    assert (first.camera, last.camera) == ("Mât", "Poignet")
    assert not first.commands
    assert last.commands == [(2.5, "Déplacer le bras")]
    assert last.time == 3.75
    assert slide(first, 1, 2, {}).getpixel((424, 372)) == (255, 0, 0)
    assert slide(last, 2, 2, {}).getpixel((424, 372)) == (0, 0, 255)


def test_no_overwrite_or_git_output(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    with pytest.raises(ValueError, match="hors du dépôt"):
        destination(tmp_path / "nested" / "trial.mp4")
    with pytest.raises(ValueError):
        destination(tmp_path / "movie.mkv")


def test_no_external_images(trial: Path) -> None:
    log = trial / "tools.jsonl"
    log.write_text(log.read_text().replace("frame-00001.png", "../frame-00001.png"))
    with pytest.raises(ValueError, match="capture"):
        observations(trial)


def test_no_silent_frame_loss(trial: Path) -> None:
    (trial / "frame-00003.png").unlink()
    with pytest.raises(FileNotFoundError):
        observations(trial)
    (trial / "tools.jsonl").write_text("")
    with pytest.raises(ValueError, match="Aucune observation"):
        observations(trial)


def test_non_monotonic_time(trial: Path) -> None:
    log = trial / "tools.jsonl"
    log.write_text(log.read_text().replace("3.75", "0"))
    with pytest.raises(ValueError, match="Horodatage"):
        observations(trial)


def test_export_ffmpeg(trial: Path, tmp_path: Path) -> None:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg et ffprobe requis pour cet essai")
    target = tmp_path / "Vidéo locale" / "test.mp4"
    assert export(trial, target) == target.resolve()
    with pytest.raises(FileExistsError):
        export(trial, target)
    stream = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(target)]
        )
    )["streams"][0]
    assert stream["codec_name"] == "h264"
    assert (stream["width"], stream["height"]) == (1280, 720)
    assert float(stream["duration"]) == pytest.approx(8, abs=0.1)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", str(target), "-f", "null", "-"], check=True
    )
