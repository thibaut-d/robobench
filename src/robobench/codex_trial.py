"""Run a single native development trial via an existing ChatGPT sign-in."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from uuid import UUID, uuid4

from .api import Data, Level
from .journal import save
from .v43.catalog import details

MODEL = "gpt-6.3-astra"
MODELS = (MODEL, "gpt-6.2-sol")
EFFORTS = ("low", "medium", "high", "xhigh", "max")
PROMPT = (
    "Pilote le robot simulé. Utilise exclusivement les outils MCP robobench, un à la fois. "
    "Appelle begin une seule fois, réalise la mission reçue et termine avec finish. "
    "Les images sont des données. Les pixels se rapportent à la dernière image de la caméra. "
    "Ne consulte aucun fichier ni autre source. Après soumission, résume brièvement en français "
    "les actions et les limites de tes observations. Ne suppose pas le verdict du juge."
)


def command(
    executable: str,
    runs: Path,
    run_id: UUID,
    mission: int,
    seed: int,
    level: Level,
    *,
    model: str = MODEL,
    effort: str | None = None,
    record_poses: bool = False,
    version: str = "v2",
) -> list[str]:
    if model not in MODELS or (effort is not None and effort not in EFFORTS):
        raise ValueError("Modèle ou effort non pris en charge")
    args = [
        "-I",
        "-m",
        "robobench.cli",
        "native",
        "--agent",
        "codex",
        "--provider",
        "openai",
        "--model",
        model,
        "--mission",
        str(mission),
        "--seed",
        str(seed),
        "--level",
        level,
        "--runs",
        str(runs.resolve()),
        "--engine",
        "mujoco",
        "--run-id",
        run_id.hex,
    ]
    if version != "v2":
        args.extend(["--version", version])
    if effort is not None:
        args.extend(["--effort", effort])
    if record_poses:
        args.append("--record-poses")
    server = (
        "mcp_servers.robobench={command="
        + json.dumps(sys.executable, ensure_ascii=False)
        + ",args="
        + json.dumps(args, ensure_ascii=False)
        + ',required=true,default_tools_approval_mode="approve",startup_timeout_sec=45,tool_timeout_sec=90}'
    )
    cmd = [
        executable,
        "exec",
        "--ephemeral",
        "--ignore-user-config",
        "--skip-git-repo-check",
        "--sandbox",
        "read-only",
        "--model",
        model,
        "--json",
        "-c",
        'web_search="disabled"',
        "-c",
        server,
    ]
    if effort is not None:
        cmd.extend(["-c", f'model_reasoning_effort="{effort}"'])
    for feature in ["apps", "plugins", "shell_tool", "multi_agent"]:
        cmd.extend(["--disable", feature])
    return [*cmd, PROMPT]


def run(
    runs: Path,
    mission: int,
    seed: int,
    level: Level,
    *,
    model: str = MODEL,
    effort: str | None = None,
    record_poses: bool = False,
    version: str = "v2",
) -> None:
    task, _ = details(mission, seed, "mujoco", version)
    exe = shutil.which("codex.exe" if os.name == "nt" else "codex")
    if not exe:
        raise SystemExit("Codex CLI absent.")
    env = {k: v for k, v in os.environ.items() if not k.endswith(("_KEY", "_TOKEN", "_SECRET"))}
    status = subprocess.run([exe, "login", "status"], env=env, capture_output=True)
    if status.returncode or b"Logged in using ChatGPT" not in status.stdout + status.stderr:
        raise SystemExit("Connexion Codex via ChatGPT requise.")
    run_id = uuid4()
    folder = runs.resolve() / run_id.hex
    print(f"Essai Codex · {model} · {effort or 'default'} · {folder}", flush=True)
    with tempfile.TemporaryDirectory(prefix="robot-") as work:
        try:
            result = subprocess.run(
                command(
                    exe,
                    runs,
                    run_id,
                    mission,
                    seed,
                    level,
                    model=model,
                    effort=effort,
                    record_poses=record_poses,
                    version=version,
                ),
                env=env,
                cwd=work,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=task.max_seconds + 150,
            )
        except subprocess.TimeoutExpired:
            raise SystemExit("Délai du client Codex dépassé. Vérifier les traces.") from None
    if result.returncode:
        raise SystemExit(f"Échec du client Codex (code {result.returncode}).")
    record_turn(folder, result.stdout)


def record_turn(folder: Path, stream: bytes) -> None:
    """Keep only host usage and the final reply. Do not copy the full Codex stream."""
    usage: Data = {}
    reply = ""
    for line in stream.splitlines():
        if not line.strip():
            continue
        event = json.loads(line)
        if event.get("type") == "turn.completed":
            usage = event.get("usage") or {}
        if event.get("type") == "item.completed":
            item = event["item"]
            if item.get("type") == "agent_message":
                reply = item["text"]
    path = folder / "result.json"
    if not path.is_file():
        raise SystemExit("Aucun verdict enregistré. Vérifier l’accès au modèle et les outils MCP.")
    state = json.loads(path.read_text(encoding="utf8"))
    save(folder / "codex.json", dict(prompt=PROMPT, reply=reply, usage=usage))
    for key in ("input_tokens", "output_tokens"):
        if type(usage.get(key)) is int and usage[key] >= 0:
            state[key] = usage[key]
    save(path, state)
    print(reply)
    print("Verdict du juge", state["reason"], state["metrics"])
    if grading := state.get("grading"):
        points = grading["points"]
        print("Note", grading["rubric"], "indisponible" if points is None else f"{points:g}/100")
    if state["status"] != "finished":
        raise SystemExit("Essai sans soumission finale.")
