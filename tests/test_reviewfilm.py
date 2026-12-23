"""Small local trajectories. No controller, OpenGL context or production archive."""

import json
import os
import shutil
import subprocess
import sys
from contextlib import ExitStack
from types import SimpleNamespace

import numpy as np
import pytest

from robobench import film_io, reviewfilm
from robobench.review_poses import trajectory


@pytest.fixture
def source(tmp_path, monkeypatch):
    monkeypatch.setenv("ROBOBENCH_RENDER_LOCKS", str(tmp_path / "locks"))
    meta = dict(verdict={"success": True}, labels=[], events=[[0, 20, "observe"]])
    (tmp_path / "8.json").write_text(json.dumps(meta))
    np.savez(tmp_path / "8.npz", q=np.arange(63.0).reshape(21, 3))
    return tmp_path


@pytest.mark.parametrize("save", [np.savez, np.savez_compressed])
def test_rows(save, tmp_path):
    path = tmp_path / "poses.npz"
    poses = np.arange(60000.0).reshape(-1, 3)
    colors = np.arange(120000, dtype=np.float32).reshape(-1, 2, 3)
    save(path, q=poses, lights=colors)
    with trajectory(path, ["a", "b"]) as (q, lights):
        for i in [0, 0, 12, 15000, len(poses) - 1]:
            assert np.array_equal(q.read(i), poses[i])
            assert np.array_equal(lights.read(i), colors[i])
        assert q.row.nbytes == 24
    assert q.stream.closed and lights.stream.closed
    with pytest.raises(ValueError, match="désynchronisés"), trajectory(path, ["a"]):
        pass


def test_reuse_and_invalidation(source, monkeypatch):
    dest = source / "dest"
    calls = []

    def write(n, meta, q, lights, speed, steps, tmp, nv, check):
        calls.append((speed, list(steps)))
        assert lights is None and not q.stream.closed
        tmp.write_bytes(b"complete")

    monkeypatch.setattr(reviewfilm, "_write", write)
    monkeypatch.setattr(reviewfilm, "validate", lambda f, count: calls.append(count))
    file = reviewfilm.render(8, source=source, dest=dest)
    assert calls == [(1, [0, 4, 8, 12, 16]), 162]
    with monkeypatch.context() as patch:
        patch.setattr("robobench.review_poses.trajectory", lambda *_: pytest.fail("NPZ ouvert"))
        assert reviewfilm.render(8, source=source, dest=dest) == file
    file.write_bytes(b"truncat!")
    reviewfilm.render(8, source=source, dest=dest)
    assert file.read_bytes() == b"complete"
    np.savez(source / "8.npz", q=np.ones((21, 3)))
    reviewfilm.render(8, source=source, dest=dest)
    assert len(calls) == 6


def test_legacy_recovery_and_failure(source, monkeypatch):
    file = source / "08-reference.mp4"
    file.write_bytes(b"legacy")
    count = []

    def validate(path, frames):
        count.append(frames)
        if path.read_bytes() != b"legacy":
            raise ValueError("Décodage incomplet")

    monkeypatch.setattr(reviewfilm, "validate", validate)
    for _ in range(2):
        reviewfilm.render(8, source=source, dest=source)
    assert count == [162]
    stamp = file.with_suffix(".mp4.json")
    stamp.unlink()
    file.write_bytes(b"bad")
    monkeypatch.setattr(reviewfilm, "_write", lambda *args: args[-3].write_bytes(b"broken"))
    with pytest.raises(ValueError, match="incomplet"):
        reviewfilm.render(8, source=source, dest=source)
    assert file.read_bytes() == b"bad"
    assert not stamp.exists() and list(source.rglob("*.mp4")) == [file]


def test_cross_process_resume(source):
    # Both processes have access to two slots. Only the scene lock prevents a duplicate.
    code = """
import sys, time
from pathlib import Path
from robobench import reviewfilm as rf
root=Path(sys.argv[1])
def write(*args):
    with (root/'calls').open('a') as log:
        log.write('1')
    time.sleep(.5)
    args[-3].write_bytes(b'complete')
rf._write=write
rf.validate=lambda *args: None
rf.render(8,source=root,dest=root,limit=2)
"""
    cmd = [sys.executable, "-c", code, str(source)]
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1")
    with subprocess.Popen(cmd, env=env) as a, subprocess.Popen(cmd, env=env) as b:
        assert a.wait(timeout=60) == b.wait(timeout=60) == 0
    assert (source / "calls").read_text() == "1"


def test_cleanup_after_crash_on_cache_hit(source, monkeypatch):
    dest = source / "dest"
    monkeypatch.setattr(reviewfilm, "_write", lambda *args: args[-3].write_bytes(b"validated"))
    monkeypatch.setattr(reviewfilm, "validate", lambda *_: None)
    video = reviewfilm.render(8, source=source, dest=dest)
    receipt = video.with_suffix(".mp4.json")
    saved = receipt.read_bytes()
    code = """
import os, sys
from pathlib import Path
from robobench.film_io import render_stage
with render_stage(Path(sys.argv[1])) as stage:
    (stage / "render.mp4").write_bytes(b"partial")
    (stage / "receipt.json").write_bytes(b"uncommitted")
    print(stage.name, flush=True)
    sys.stdin.read(1)
    os._exit(87)
"""
    cmd = [sys.executable, "-c", code, str(dest)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as worker:
        stage = dest / worker.stdout.readline().strip().decode()
        film_io.cleanup_renders(dest)
        assert (stage / "render.mp4").read_bytes() == b"partial"
        worker.communicate(input=b"x", timeout=30)
        assert worker.returncode == 87
    assert stage.exists()
    monkeypatch.setattr(reviewfilm, "_write", lambda *_: pytest.fail("Nouvel encodage"))
    assert reviewfilm.render(8, source=source, dest=dest) == video
    assert not stage.exists()
    assert video.read_bytes() == b"validated" and receipt.read_bytes() == saved


def test_cleanup_waits_for_encoder_after_python_exit(source):
    # Keep a child alive deterministically after its producer dies and the pipe closes.
    child = """
import sys, time
from pathlib import Path
sys.stdin.buffer.read()
print("draining", file=sys.stderr, flush=True)
deadline = time.monotonic() + 30
while not Path(sys.argv[1]).exists() and time.monotonic() < deadline:
    time.sleep(.02)
"""
    code = """
import os, sys
from pathlib import Path
from robobench.film_io import encoder, render_stage
root = Path(sys.argv[1])
with render_stage(root) as stage:
    (stage / "render.mp4").write_bytes(b"pending")
    with encoder([sys.executable, "-c", sys.argv[2], str(root / "finish")]):
        os._exit(87)
"""
    cmd = [sys.executable, "-c", code, str(source), child]
    with subprocess.Popen(cmd, stderr=subprocess.PIPE) as worker:
        try:
            assert worker.stderr.readline().strip() == b"draining"
            assert worker.wait(timeout=30) == 87
            (stage,) = source.glob(".robobench-render-*")
            film_io.cleanup_renders(source)
            assert (stage / "render.mp4").read_bytes() == b"pending"
            assert (stage / "active.lock").exists()
        finally:
            (source / "finish").touch()
        assert worker.stderr.read() == b""
    film_io.cleanup_renders(source)
    assert not stage.exists()


def test_cleanup_ignores_foreign_files_and_incomplete_markers(tmp_path):
    def candidate(name):
        directory = tmp_path / name
        directory.mkdir()
        (directory / "render.mp4").write_bytes(b"keep")
        (directory / ".ready-v1").touch()
        (directory / "active.lock").touch()
        return directory

    candidate("tmp123")
    incomplete, unowned, foreign, nested = [
        candidate(f".robobench-render-{i:032x}") for i in range(4)
    ]
    (incomplete / ".ready-v1").unlink()
    (unowned / "active.lock").unlink()
    (foreign / "other.txt").touch()
    (nested / "receipt.json").mkdir()
    before = set(tmp_path.rglob("*"))
    with film_io.render_stage(tmp_path) as stage:
        (stage / "plan.jpg").touch()
    assert set(tmp_path.rglob("*")) == before


def test_cleanup_retries_a_busy_file(tmp_path, monkeypatch):
    # A late reader may still have the file open after the encoder has exited.
    with monkeypatch.context() as patch:
        with film_io.render_stage(tmp_path) as stage:
            partial = stage / "render.mp4"
            partial.touch()

            def deny_removal(path):
                assert path == partial
                raise PermissionError

            patch.setattr(type(partial), "unlink", deny_removal)

    assert partial.exists() and (stage / "retired.lock").exists()
    film_io.cleanup_renders(tmp_path)
    assert not stage.exists()


def test_cli_deduplicates_before_loading(source, monkeypatch):
    seen = []
    monkeypatch.setattr(
        sys,
        "argv",
        ["reviewfilm", "go", "8", "22", "27", "8", "--source", str(source), "--jobs", "2"],
    )
    monkeypatch.setattr(
        reviewfilm, "render", lambda n, check, **kw: seen.append((n, check, kw["limit"]))
    )
    monkeypatch.setenv("OPENBLAS_NUM_THREADS", "1")
    reviewfilm.main()
    assert seen == [(8, False, 2)]


def test_do_not_publish_if_inputs_change(source, monkeypatch):
    dest = source / "dest"

    def write(*args):
        args[-3].write_bytes(b"partial")
        (source / "8.json").write_text("{}")

    monkeypatch.setattr(reviewfilm, "_write", write)
    monkeypatch.setattr(reviewfilm, "validate", lambda *_: None)
    with pytest.raises(ValueError, match="modifiée"):
        reviewfilm.render(8, source=source, dest=dest)
    assert not list(dest.iterdir())


@pytest.mark.parametrize(("holder", "incoming"), [(1, 2), (2, 1), (2, 2)])
def test_shared_capacity_across_processes(source, holder, incoming):
    code = """
import sys
from robobench.film_io import reserve
with reserve("render", int(sys.argv[1])):
    print("admitted", flush=True)
"""
    cmd = [sys.executable, "-c", code, str(incoming)]
    with film_io.reserve("render", holder):
        child = subprocess.Popen(cmd, stdout=subprocess.PIPE)
        first = child.stdout.readline().strip()
    with child:
        rest, _ = child.communicate(timeout=30)
    assert child.returncode == 0
    if min(holder, incoming) == 1:
        assert first == b"En attente de render"
        assert rest.strip() == b"admitted"
    else:
        assert first == b"admitted"


def test_three_sessions_restore_capacity_on_exit(source):
    # B keeps the higher slot. C advertises a lower limit even between renders.
    code = """
import sys
from robobench.film_io import render_session, reserve
with reserve("render", 2) if sys.argv[1] == "B" else render_session(1):
    print("ready", flush=True)
    sys.stdin.read(1)
"""
    root = source / "locks"
    with film_io.render_session(2), ExitStack() as children:

        def start(name):
            cmd = [sys.executable, "-c", code, name]
            child = children.enter_context(
                subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            )
            assert child.stdout.readline().strip() == b"ready"
            return child

        with film_io.reserve("render", 2):
            b = start("B")
            assert all(film_io._occupied(root / f"render-{i}.lock") for i in (0, 1))
            c = start("C")
        # A has finished its first scene. B alone fills the reduced budget.
        assert film_io._claim(root, "render", 2) is None
        c.communicate(input=b"x", timeout=30)
        assert c.returncode == 0
        slot = film_io._claim(root, "render", 2)
        assert slot is not None
        with slot:
            assert b.poll() is None
            assert all(film_io._occupied(root / f"render-{i}.lock") for i in (0, 1))
            assert film_io._claim(root, "render", 2) is None
        b.communicate(input=b"x", timeout=30)
        assert b.returncode == 0


def test_limit_between_scenes_and_higher_slot(source):
    root = source / "locks"
    with film_io.render_session(1), film_io.reserve("render", 2):
        assert film_io._claim(root, "render", 2) is None

    # Slot zero is now free. A job in slot one still counts against a new limit.
    with film_io._try_lock(root / "render-1.lock"):
        assert film_io._claim(root, "render", 1) is None
        with film_io.reserve("render", 2):
            assert film_io._occupied(root / "render-0.lock")


def test_capacity_and_crash(source, monkeypatch):
    monkeypatch.setenv("ROBOBENCH_RENDER_JOBS", "2")
    cmd = [
        sys.executable,
        "-c",
        "from robobench.film_io import reserve; import os, sys\n"
        "with reserve('render', 2):\n print('ready',flush=True);sys.stdin.read(1);os._exit(7)",
    ]
    root = source / "locks"
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
        assert child.stdout.readline().strip() == b"ready"
        with film_io.reserve("render", film_io.jobs()):
            assert all(film_io._occupied(root / f"render-{i}.lock") for i in (0, 1))
            assert film_io._claim(root, "render", 3) is None
        # Exit the actual worker without cleanup, even with a Windows venv launcher.
        child.communicate(input=b"x", timeout=30)
        assert child.returncode == 7
    with film_io.reserve("render", 3), film_io.reserve("render", 3):
        third = film_io._claim(root, "render", 3)
        assert third is not None
        third.close()
    monkeypatch.setenv("ROBOBENCH_RENDER_JOBS", "0")
    with pytest.raises(ValueError):
        film_io.jobs()


def test_crash_with_live_ffmpeg(source):
    if not shutil.which("ffmpeg"):
        pytest.skip("FFmpeg requis")
    # Exit the interpreter itself, bypassing all context managers and the venv launcher.
    code = """
import os
from robobench.film_io import encoder, render_session, reserve
cmd = ["ffmpeg", "-v", "error", "-progress", "pipe:1", "-f", "rawvideo",
       "-pix_fmt", "rgb24", "-s", "64x64", "-i", "-", "-f", "null", "-"]
with render_session(1), reserve("scene-6"), reserve("render", 1), encoder(cmd) as pipe:
    pipe.write(bytes(3 * 64 * 64 * 3))
    pipe.flush()
    os._exit(87)
"""
    root = source / "locks"
    with film_io.render_session(2):
        run = subprocess.run([sys.executable, "-c", code], capture_output=True, timeout=30)
        assert run.returncode == 87, run.stderr
        # FFmpeg inherits stdout. The final progress report and EOF arrive after the crash.
        assert b"frame=3" in run.stdout.splitlines()
        assert run.stdout.splitlines()[-1] == b"progress=end"
        with ExitStack() as stack:
            for name, capacity in [("scene-6", 1), ("render", 2), ("render", 2)]:
                lock = film_io._claim(root, name, capacity)
                assert lock is not None
                stack.enter_context(lock)
            assert film_io._claim(root, "render", 2) is None
    assert not any(film_io._occupied(path) for path in root.glob("*.lock"))


def test_abort_encoder(monkeypatch):
    popen = subprocess.Popen
    processes = []

    def launch(*args, **kwargs):
        processes.append(popen(*args, **kwargs))
        return processes[-1]

    monkeypatch.setattr(subprocess, "Popen", launch)
    with (
        pytest.raises(KeyboardInterrupt),
        film_io.encoder([sys.executable, "-c", "import time; time.sleep(60)"]) as pipe,
    ):
        raise KeyboardInterrupt
    assert pipe.closed and processes[0].returncode is not None
    with (
        pytest.raises(subprocess.CalledProcessError),
        film_io.encoder([sys.executable, "-c", "raise SystemExit(2)"]),
    ):
        pass


def test_cleanup_on_render_exception(source, monkeypatch):
    from robobench import review_frames as views

    closed = []
    rig = SimpleNamespace(m=SimpleNamespace(nq=3), close=lambda: closed.append("rig"))
    studio = SimpleNamespace(close=lambda: closed.append("studio"))
    monkeypatch.setattr(views, "Simulator", lambda *_: rig)
    monkeypatch.setattr(views, "Studio", lambda *_: studio)
    meta = json.loads((source / "8.json").read_bytes())
    with trajectory(source / "8.npz", []) as (poses, lights):
        with pytest.raises(RuntimeError), views.frames(8, meta, poses, lights, 1):
            views.bar(8, "test", 0, 1, False)
            views.bar(8, "test", 1, 1, False)
            assert views.bar.cache_info().currsize == 1
            raise RuntimeError("interruption")
    assert closed == ["studio", "rig"] and not views.bar.cache_info().currsize


def test_ffmpeg_timeline(tmp_path):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg et ffprobe requis")
    tmp = tmp_path / "sample.mp4"
    with (
        film_io.reserve("render", film_io.jobs()),
        film_io.encoder(reviewfilm._command(tmp, False)) as pipe,
    ):
        pipe.write(bytes(1920 * 1080 * 3))
        pipe.write(b"\xff" * (1920 * 1080 * 3))
    with film_io.reserve("render", film_io.jobs()):
        assert float(film_io.validate(tmp, 158)["duration"]) == 6.32
        with pytest.raises(ValueError):
            film_io.validate(tmp, 157)
