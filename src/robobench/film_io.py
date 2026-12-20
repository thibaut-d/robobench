"""Shared admission and subprocess lifetime for local video exports."""

import errno
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager, nullcontext, suppress
from contextvars import ContextVar
from pathlib import Path
from typing import IO, BinaryIO
from uuid import uuid4

from .api import Data


def _lock_root() -> Path:
    if folder := os.getenv("ROBOBENCH_RENDER_LOCKS"):
        return Path(folder).resolve()
    # Per-process TEMP directories differ between sandboxed agent sessions.
    root = Path(__file__).resolve().parents[2]
    if (root / "src/robobench/film_io.py").is_file():
        return root / ".robobench/locks"
    return Path.home() / ".cache/robobench/locks"


def _try_lock(path: Path, *, create: bool = True) -> BinaryIO | None:
    # Never unlink shared slot files. A waiter may already have the same inode open.
    handle = path.open("a+b" if create else "r+b")
    try:
        if sys.platform == "win32":
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        handle.close()
        if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
            raise
        return None
    return handle


def _occupied(path: Path) -> bool:
    probe = _try_lock(path)
    if probe is None:
        return True
    probe.close()
    return False


@contextmanager
def _admission(root: Path) -> Iterator[None]:
    """Serialize limit registration and slot allocation, never the work itself."""
    root.mkdir(parents=True, exist_ok=True)
    while (guard := _try_lock(root / "admission-0.lock")) is None:
        time.sleep(0.05)
    with guard:
        yield


@contextmanager
def render_session(capacity: int) -> Iterator[None]:
    """Advertise a limit while queued, rendering or between scenes. Reuse idle files."""
    if capacity < 1:
        raise ValueError("Nombre de places strictement positif requis")
    root = _lock_root()
    with _admission(root):
        i = 0
        while (lease := _try_lock(root / f"limit-{capacity}-{i}.lock")) is None:
            i += 1
    with lease:
        yield


def _slot(root: Path, name: str, capacity: int) -> BinaryIO | None:
    for i in range(capacity):
        lock = _try_lock(root / f"{name}-{i}.lock")
        if lock is not None:
            return lock
    return None


def _claim(root: Path, name: str, capacity: int) -> BinaryIO | None:
    if name != "render":
        return _slot(root, name, capacity)
    with _admission(root):
        for path in root.glob("limit-*-*.lock"):
            limit = int(path.stem.split("-")[1])
            if limit < capacity and _occupied(path):
                capacity = limit
        # A higher-numbered slot can still be active after the limit drops.
        if sum(_occupied(p) for p in root.glob("render-*.lock")) >= capacity:
            return None
        return _slot(root, name, capacity)


@contextmanager
def reserve(name: str, capacity: int = 1) -> Iterator[None]:
    """Cross-process slots. The OS releases ownership even on abnormal exit."""
    if capacity < 1:
        raise ValueError("Nombre de places strictement positif requis")
    root = _lock_root()
    root.mkdir(parents=True, exist_ok=True)
    # Standalone exports participate in the same budget as multi-scene commands.
    with render_session(capacity) if name == "render" else nullcontext():
        waiting = False
        while True:
            lock = _claim(root, name, capacity)
            if lock is not None:
                with lock:
                    yield
                return
            if not waiting:
                print(f"En attente de {name}", flush=True)
                waiting = True
            time.sleep(0.25)


def jobs() -> int:
    limit = int(os.getenv("ROBOBENCH_RENDER_JOBS", "1"))
    if limit < 1:
        raise ValueError("ROBOBENCH_RENDER_JOBS doit être positif")
    return limit


_STAGE = re.compile(r"\.robobench-render-[a-f0-9]{32}")
_OUTPUTS = {"render.mp4", "plan.jpg", "receipt.json"}
_LEASE: ContextVar[BinaryIO | None] = ContextVar("render_lease", default=None)


def _remove_stage(folder: Path) -> None:
    # A unique directory is never reused. Never descend into an unexpected tree.
    if folder.is_symlink() or folder.is_junction() or not folder.is_dir():
        return
    ready = folder / ".ready-v1"
    if not ready.is_file() or ready.stat().st_size:
        return
    files = list(folder.iterdir())
    lock, retired = folder / "active.lock", folder / "retired.lock"
    if (lock in files) == (retired in files):
        return
    allowed = _OUTPUTS | {ready.name, lock.name, retired.name}
    if any(p.name not in allowed or p.is_symlink() or not p.is_file() for p in files):
        return
    if lock in files:
        # POSIX flock survives in the encoder. On Windows an inherited open
        # handle prevents rename even after the Python owner has died.
        lease = _try_lock(lock, create=False)
        if lease is None:
            return
        lease.close()
        lock.rename(retired)
    # A previous cleanup may have stopped after retiring the private lock.
    for path in files:
        if path.name in _OUTPUTS:
            path.unlink()
    retired.unlink()
    ready.unlink()
    folder.rmdir()


def cleanup_renders(parent: Path) -> None:
    """Reclaim only inactive RoboBench scratch directories, never published files."""
    with suppress(OSError):
        for folder in parent.glob(".robobench-render-*"):
            if _STAGE.fullmatch(folder.name):
                # Another cleaner or a still-open Windows handle can win the race.
                with suppress(OSError):
                    _remove_stage(folder)


@contextmanager
def render_stage(parent: Path) -> Iterator[Path]:
    """Keep the output and its receipt on the destination volume until publication."""
    cleanup_renders(parent)
    folder = parent / f".robobench-render-{uuid4().hex}"
    folder.mkdir(mode=0o700)
    try:
        lease = _try_lock(folder / "active.lock")
        if lease is None:
            raise RuntimeError("Répertoire temporaire déjà occupé")
        with lease:
            # Only advertise a directory after its owner has locked it.
            (folder / ".ready-v1").touch(exist_ok=False)
            token = _LEASE.set(lease)
            try:
                yield folder
            finally:
                _LEASE.reset(token)
    finally:
        cleanup_renders(parent)


def filters(first: int, last: int) -> str:
    """Keep title and closing cards for the specified total frame counts."""
    return (
        "vflip,scale=out_color_matrix=bt709,format=yuv420p,"
        f"tpad=start={first - 1}:start_mode=clone:stop={last - 1}:stop_mode=clone"
    )


@contextmanager
def encoder(cmd: list[str]) -> Iterator[IO[bytes]]:
    """Send frames synchronously. Abort the child before closing a failed pipe."""
    # File encoders do not write to stdout. Give them a duplicate of the
    # private lease there so a hard exit cannot expose their live output.
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=_LEASE.get())
    assert proc.stdin is not None
    try:
        yield proc.stdin
        proc.stdin.close()
        if proc.wait(timeout=120):
            raise subprocess.CalledProcessError(proc.returncode, cmd)
    except BaseException:
        if proc.poll() is None:
            proc.kill()
        with suppress(OSError):
            proc.stdin.close()
        proc.wait()
        raise


def validate(video: Path, frames: int) -> Data:
    """Check both the container and the number of frames actually decoded."""
    probe = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=codec_name,width,height,avg_frame_rate,duration,nb_frames,pix_fmt,color_space",
            "-of",
            "json",
            str(video),
        ],
        timeout=30,
    )
    streams = json.loads(probe)["streams"]
    desc = streams[0] if streams else {}
    expected = dict(
        codec_name="h264",
        width=1920,
        height=1080,
        avg_frame_rate="25/1",
        nb_frames=str(frames),
        pix_fmt="yuv420p",
        color_space="bt709",
    )
    if not expected.items() <= desc.items() or float(desc.get("duration", -1)) != frames / 25:
        raise ValueError(f"Flux vidéo incohérent dans {video}")
    progress = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-threads",
            "3",
            "-i",
            str(video),
            "-map",
            "0:v:0",
            "-fps_mode",
            "passthrough",
            "-progress",
            "pipe:1",
            "-f",
            "null",
            "-",
        ],
        timeout=max(120, frames),
    )
    decoded = [line for line in progress.splitlines() if line.startswith(b"frame=")]
    if not decoded or int(decoded[-1].split(b"=")[1]) != frames:
        raise ValueError(f"Décodage incomplet de {video}")
    return desc
