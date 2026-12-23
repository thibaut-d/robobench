import json
import subprocess
import sys
import tomllib
from pathlib import Path
from uuid import uuid4

import pytest

from robobench import cli, codex_trial
from robobench.journal import save


def test_astra_host(tmp_path):
    trial_id = uuid4()
    cmd = codex_trial.command("codex", tmp_path / "é space", trial_id, 6, 43, "C")
    assert cmd[cmd.index("--model") + 1] == "gpt-6.3-astra"
    assert "--ignore-user-config" in cmd and "--ephemeral" in cmd
    assert "--oss" not in cmd and "shell_tool" in cmd and "read-only" in cmd
    cfg = tomllib.loads(next(v for v in cmd if v.startswith("mcp_servers.")))
    server = cfg["mcp_servers"]["robobench"]
    assert server["command"] == sys.executable
    assert trial_id.hex in server["args"]
    assert str(tmp_path / "é space") in server["args"]
    assert "native" in server["args"]
    assert "--record-poses" not in server["args"]
    cmd = codex_trial.command("codex", tmp_path, trial_id, 20, 42, "C", record_poses=True)
    cfg = tomllib.loads(next(v for v in cmd if v.startswith("mcp_servers.")))
    assert "--record-poses" in cfg["mcp_servers"]["robobench"]["args"]


def test_remote_opt_in(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["robobench", "astra"])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 2


def test_api_login_refused(monkeypatch, tmp_path):
    monkeypatch.setattr(codex_trial.shutil, "which", lambda _: "codex")

    def fake(cmd, **kwargs):
        assert cmd[1:] == ["login", "status"]
        assert "OPENAI_API_KEY" not in kwargs["env"]
        return subprocess.CompletedProcess(cmd, 0, b"Logged in using an API key", b"")

    monkeypatch.setenv("OPENAI_API_KEY", "test")
    monkeypatch.setattr(subprocess, "run", fake)
    with pytest.raises(SystemExit, match="ChatGPT"):
        codex_trial.run(tmp_path, 6, 42, "C")


def test_host_usage_and_judge(tmp_path: Path):
    path = tmp_path / "result.json"
    stream = b'{"type":"item.completed","item":{"type":"agent_message","text":"ok"}}\n{"type":"turn.completed","usage":{"input_tokens":74,"cached_input_tokens":30,"output_tokens":4}}'
    with pytest.raises(SystemExit, match="Aucun verdict"):
        codex_trial.record_turn(tmp_path, stream)
    save(path, dict(success=False, status="finished", reason="test", metrics={}, cost_usd=None))
    codex_trial.record_turn(tmp_path, stream)
    result = json.loads(path.read_text(encoding="utf-8"))
    assert not result["success"] and result["cost_usd"] is None
    assert (result["input_tokens"], result["output_tokens"]) == (74, 4)
    host = json.loads((tmp_path / "codex.json").read_text(encoding="utf-8"))
    assert host["reply"] == "ok" and host["usage"]["cached_input_tokens"] == 30


@pytest.mark.parametrize("model", codex_trial.MODELS)
@pytest.mark.parametrize("effort", ["low", "medium", "high"])
def test_model_effort_pair(tmp_path, model, effort):
    cmd = codex_trial.command("codex", tmp_path, uuid4(), 1, 42, "C", model=model, effort=effort)
    assert cmd[cmd.index("--model") + 1] == model
    assert f'model_reasoning_effort="{effort}"' in cmd
    args = tomllib.loads(next(v for v in cmd if v.startswith("mcp_servers.")))["mcp_servers"][
        "robobench"
    ]["args"]
    assert args[args.index("--model") + 1] == model
    assert args[args.index("--effort") + 1] == effort


def test_comparison_requires_remote_opt_in(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        ["robobench", "codex", "--mission", "1", "--model", "gpt-6.2-sol", "--effort", "low"],
    )
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 2


def test_complete_comparison_matrix(monkeypatch, tmp_path):
    from robobench.science import MISSIONS

    assert list(MISSIONS) == list(range(1, 21))
    calls = []

    def capture(runs, mission, seed, level, *, model, effort, record_poses, version):
        assert version == "v4.3"
        assert not record_poses
        calls.append((mission, seed, level, model, effort))

    monkeypatch.setattr(codex_trial, "run", capture)
    for model in codex_trial.MODELS:
        for effort in ("low", "medium", "high"):
            for mission in MISSIONS:
                args = [
                    "robobench",
                    "codex",
                    "--mission",
                    str(mission),
                    "--seed",
                    "42",
                    "--level",
                    "C",
                    "--model",
                    model,
                    "--effort",
                    effort,
                    "--allow-remote",
                    "--runs",
                    str(tmp_path),
                ]
                monkeypatch.setattr(sys, "argv", args)
                cli.main()
                assert calls[-1] == (mission, 42, "C", model, effort)
    assert len(set(calls)) == 120
