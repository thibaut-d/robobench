"""Protocol and scoring wiring on synthetic data only. No physical measurements."""

import json
import sys
from contextlib import contextmanager
from pathlib import Path

import httpx
import pytest

from robobench import agent, benchmark, launch, native
from robobench.api import Robot
from robobench.ipc import RobotError
from robobench.journal import append, record
from robobench.providers import ProviderError, Reply, load
from robobench.scenes import layout, palette
from robobench.science import report


class CameraDouble:
    def call(self, name, args):
        assert name == "observe"
        return {"image": "cGl4ZWw="}


class Script:
    def __init__(self, *answers):
        self.answers = iter(answers)

    def complete(self, messages, tools, *, timeout):
        assert not any("truth" in str(m) for m in messages)
        item = next(self.answers)
        if isinstance(item, Exception):
            raise item
        return item


def tool(name, **args):
    return Reply("", [dict(id="1", name=name, arguments=args)], input_tokens=5, output_tokens=2)


def test_budget_validation_retry(tmp_path):
    robot = Robot(CameraDouble(), "A")
    model = Script(
        ProviderError("429", retryable=True, retry_after=0),
        tool("get_lidar"),
        tool("finish", answer={}),
    )
    state = agent.run(robot, model, tmp_path, "mission", 2, 3, 3)
    assert state["actions"] == 2 and state["requests"] == 3 and state["answer"] == {}
    assert state["cost_usd"] is None and state["input_tokens"] is None
    assert "429" in (tmp_path / "events.jsonl").read_text(encoding="utf-8")


def test_abandon_budget_context(tmp_path):
    robot = Robot(CameraDouble())
    assert agent.run(robot, Script(Reply("stop")), tmp_path, "", 3, 3, 2)["status"] == "abandoned"
    script = Script(tool("observe", camera="wrist"))
    assert agent.run(robot, script, tmp_path, "", 3, 3, 1)["status"] == "budget"
    conversation = [dict(role="system"), dict(role="user")] + [
        dict(role=role, n=n) for n in range(10) for role in ("assistant", "tool")
    ]
    assert agent.context(conversation, 1) == conversation[:2] + conversation[-2:]


@contextmanager
def synthetic(root, folder, cfg):
    assert cfg["experiment"] and cfg["port"] == 0 and cfg["scene"] == "room"
    append(
        folder / "truth.jsonl",
        time=0,
        objects=layout("room", 0),
        colors=palette(0),
        collisions=None,
    )
    yield Robot(CameraDouble(), cfg["level"])


def test_benchmark(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENAI_API_KEY", "test-only")
    monkeypatch.setattr(
        launch,
        "command",
        lambda root, engine: [sys.executable, str(Path(__file__).with_name("worker_double.py"))],
    )

    def handler(req):
        data = json.loads(req.content)
        assert "data:image/png" in str(data) and "red1" not in str(data)
        assert "get_lidar" not in str(data)
        return httpx.Response(
            200,
            json={
                "usage": {"prompt_tokens": 15, "completion_tokens": 9},
                "choices": [
                    {
                        "finish_reason": "tool_calls",
                        "message": {
                            "tool_calls": [
                                {
                                    "id": "one",
                                    "function": {
                                        "name": "finish",
                                        "arguments": json.dumps({"answer": {"rouges": 2}}),
                                    },
                                }
                            ]
                        },
                    }
                ],
            },
        )

    profile = load(Path("config/models.toml"), "local", transport=httpx.MockTransport(handler))
    folder = benchmark.experiment(tmp_path, tmp_path, profile, 2, 0, "B", 1)
    result = json.loads((folder / "result.json").read_text(encoding="utf-8"))
    assert result["engine"] == "mujoco" and result["gripper"] == "2F-85"
    assert (
        json.loads((folder / "config.json").read_text(encoding="utf-8"))["simulator"]["engine"]
        == "mujoco"
    )
    assert result["success"] and result["input_tokens"] == 15 and result["cost_usd"] is None
    assert (folder / "settled").exists()
    assert result["sim_seconds"] >= 0.65
    assert "red1" not in (folder / "tools.jsonl").read_text(encoding="utf-8")
    assert (folder / "frame-00001.png").read_bytes() == b"pixel"
    report(tmp_path, tmp_path / "out")
    assert len(list((tmp_path / "out").glob("comparison.*"))) == 3


def test_remote_requires_budget(tmp_path):
    model = load(Path("config/models.toml"), "sol")
    for allow, limit in ((False, 5), (True, None)):
        with pytest.raises(ValueError):
            benchmark.experiment(tmp_path, tmp_path, model, 1, 1, "C", limit, allow_remote=allow)


@pytest.mark.parametrize(("engine", "gripper"), [("mujoco", "2F-85"), ("isaac", "2F-140")])
def test_native(monkeypatch, tmp_path, engine, gripper):
    monkeypatch.setattr(native, "session", synthetic)
    trial = native.Trial(tmp_path, tmp_path, 2, 0, "B", "host", "test", "test", engine=engine)
    with pytest.raises(RobotError, match="BEGIN_REQUIRED"):
        trial.call("observe", {})
    intro = trial.call("begin", {})
    assert "mission" in intro and "image" in intro
    assert trial.call("finish", {"answer": {"rouges": 2}}) == {"submitted": True}
    with pytest.raises(RobotError, match="TRIAL_CLOSED"):
        trial.call("begin", {})
    assert trial.state["success"] and trial.state["agent"] == "native/host"
    assert trial.state["engine"] == engine and trial.state["gripper"] == gripper
    assert (
        json.loads((trial.folder / "config.json").read_text(encoding="utf-8"))["simulator"][
            "engine"
        ]
        == engine
    )
    assert trial.state["input_tokens"] is None


def test_frames(tmp_path):
    record(tmp_path, 1, "observe", {"camera": "mast"}, CameraDouble().call("observe", {}), 0)
    assert (tmp_path / "frame-00001.png").read_bytes() == b"pixel"
    assert "frame-00001.png" in (tmp_path / "tools.jsonl").read_text(encoding="utf-8")
