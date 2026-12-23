"""Run from the repository root or pass absolute paths."""

import argparse
import asyncio
import json
import os
import shutil
import subprocess
import sys
from datetime import date
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from uuid import UUID

from . import flexsort, protocol32, softcourse
from .api import Robot, catalog
from .flexsort.tools import Robot as FlexSortRobot
from .ipc import PORT, Client
from .scenes import CHALLENGES, SCENES
from .science import MISSIONS
from .softbench import SCENE as SOFT
from .softbench.tools import ForceRobot
from .sorting import MISSION as SORTING
from .sorting.tools import SortingRobot
from .v3 import __main__ as reference
from .v3.catalog import CATALOG
from .v3.catalog import SCENES as NEW_SCENES
from .v4 import catalog as v4
from .v5 import VERSION as PILOT
from .v5 import WEEDING
from .v41 import catalog as v41
from .v42 import catalog as v42
from .v43 import catalog as v43


def doctor() -> None:
    print("Python", sys.version)
    print("Espace libre (Go)", round(shutil.disk_usage(".").free / 1e9, 1))
    try:
        print("MuJoCo", version("mujoco"), "· moteur par défaut · pince Robotiq 2F-85")
    except PackageNotFoundError:
        print("MuJoCo absent. Exécuter uv sync --locked.")
    print(
        "Isaac Sim 6.2 (optionnel) · référence NVIDIA : RTX 4080, 16 Go VRAM, 32 Go RAM, SSD 50 Go"
    )
    if shutil.which("nvidia-smi"):
        subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv"],
            check=True,
        )
    else:
        print("nvidia-smi introuvable")


def main() -> None:
    parser = argparse.ArgumentParser(prog="robobench")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor")
    listing = sub.add_parser("missions")
    reference.configure(
        sub.add_parser(
            "reference", help="Parcours physiques sans modèle, dont la v5 en développement"
        )
    )
    qualify = sub.add_parser("qualify", help="Tests locaux scriptés, aucun modèle IA")
    qualify.add_argument("--suite", choices=("core", "physics", "all"), default="all")
    qualify.add_argument("--repeat", type=int, default=1)
    qualify.add_argument(
        "--tolerance", action="store_true", help="Tester aussi les variations de prise"
    )
    sub.add_parser("assets", help="Préparer les modèles MuJoCo UR10e et Robotiq 2F-85")
    demo = sub.add_parser("demo", help="Exécuter la démonstration de préhension MuJoCo")
    demo.add_argument("--headless", action="store_true")
    export = sub.add_parser("export")
    export.add_argument("--out", type=Path, required=True)
    export.add_argument("--scene", choices=SCENES, default="room")
    export.add_argument("--seed", type=int, default=0)
    archive = sub.add_parser("archive", help="Extraire une série légère depuis les traces locales")
    archive.add_argument("--runs", type=Path, nargs="+", required=True)
    archive.add_argument("--out", type=Path, required=True)
    archive.add_argument("--seeds", type=int, nargs="+", required=True)
    archive.add_argument("--repeat", type=int, default=1)
    archive.add_argument("--date", type=date.fromisoformat, required=True)
    archive.add_argument("--revision", default="unknown")
    archive.add_argument(
        "--version",
        choices=(
            "robobench-v1",
            "robobench-v2",
            "robobench-v3",
            "robobench-v3.2",
            "robobench-v4",
            "robobench-v4.1",
            "robobench-v4.2",
            "robobench-v4.3",
        ),
        default="robobench-v1",
    )
    scores = sub.add_parser("scores", help="Recalculer ou comparer des archives publiques")
    scores.add_argument("--input", nargs="+", type=Path, required=True)
    scores.add_argument("--out", type=Path, required=True)
    scores.add_argument("--check", action="store_true")
    rep = sub.add_parser("report")
    rep.add_argument("--out", type=Path, default=Path("reports"))
    sim = sub.add_parser("sim")
    sim.add_argument(
        "--scene",
        choices=(
            *SCENES,
            *CHALLENGES,
            *NEW_SCENES,
            protocol32.SCENE,
            *v4.SCENES,
            *v41.SCENES,
            WEEDING.scene,
            SORTING.scene,
            flexsort.MISSION.scene,
            *softcourse.SCENES,
            SOFT,
        ),
        default="fixed",
    )
    sim.add_argument("--version", choices=("v4.2", "v4.3", PILOT))
    sim.add_argument("--headless", action="store_true")
    tutorial = sub.add_parser("tutorial")
    tutorial.add_argument("--controller", choices=("cumotion", "pink"), default="cumotion")
    mcp = sub.add_parser("mcp")
    from .codex_trial import EFFORTS, MODEL, MODELS

    astra = sub.add_parser("astra", help="Une mission avec Astra et le réglage par défaut de Codex")
    codex = sub.add_parser("codex", help="Une mission avec un modèle et un effort explicites")
    codex.add_argument("--model", choices=MODELS, required=True)
    codex.add_argument("--effort", choices=EFFORTS, required=True)
    codex.add_argument("--mission", type=int, required=True, choices=tuple(CATALOG))
    astra.set_defaults(model=MODEL, effort=None)
    astra.add_argument("--mission", type=int, default=6, choices=tuple(CATALOG))
    for client, series in [(astra, "astra"), (codex, "codex")]:
        client.add_argument("--seed", type=int, default=42)
        client.add_argument("--runs", type=Path, default=Path("runs") / series)
        client.add_argument(
            "--allow-remote",
            action="store_true",
            required=True,
            help="Envoyer les observations au modèle hébergé et utiliser le quota Codex",
        )
    native = sub.add_parser("native")
    for client in (astra, codex, native):
        client.add_argument(
            "--record-poses",
            action="store_true",
            help="Enregistrer les poses MuJoCo pour le rendu local",
        )
    native.add_argument("--run-id", type=UUID, help=argparse.SUPPRESS)
    native.add_argument("--effort", help="Effort demandé au client natif")
    native.add_argument("--agent", required=True)
    native.add_argument("--provider", required=True)
    native.add_argument("--model", required=True)
    native.add_argument("--mission", type=int, required=True, choices=tuple(CATALOG))
    rpc = sub.add_parser("call")
    rpc.add_argument("name")
    rpc.add_argument("args", nargs="?", default="{}")
    bench = sub.add_parser("bench")
    bench.add_argument("--profiles", nargs="+", default=["local"])
    bench.add_argument("--config", type=Path, default=Path("config/models.toml"))
    bench.add_argument("--missions", nargs="+", type=int, choices=tuple(CATALOG), default=[1])
    for p in (listing, bench, native, astra, codex):
        p.add_argument(
            "--version",
            choices=("v2", "v3", "v3.2", "v4", "v4.1", "v4.2", "v4.3")
            + ((PILOT, softcourse.VERSION) if p is listing else ()),
            default="v2",
        )
    bench.add_argument("--repeat", type=int, default=1)
    bench.add_argument("--max-requests", type=int)
    bench.add_argument("--allow-remote", action="store_true")
    for p in (sim, bench, tutorial, native):
        p.add_argument("--isaac", type=Path, help="Installation NVIDIA (sélectionne Isaac Sim)")
    for p in (bench, sim, rep, native, demo):
        p.add_argument("--runs", type=Path, default=Path("runs"))
    for p in (sim, bench, native):
        p.add_argument(
            "--engine", choices=("mujoco", "isaac"), help="Moteur de simulation (défaut : mujoco)"
        )
        p.add_argument("--seed", type=int, default=None)
    for p in (sim, mcp, rpc, bench, native, astra, codex):
        p.add_argument("--level", choices=("A", "B", "C"), default="C")
    for p in (sim, mcp, rpc):
        p.add_argument("--port", type=int, default=PORT)
    for client in (rpc, mcp):
        station = client.add_mutually_exclusive_group()
        station.add_argument(
            "--flexsort", action="store_true", help="Convoyeur mixte à effort réglable"
        )
        station.add_argument("--sorting", action="store_true", help="Poste de tri v5-dev")
        station.add_argument(
            "--softbench", action="store_true", help="Banc de préhension à effort régulé"
        )
    options = parser.parse_args()
    endpoint = (
        FlexSortRobot
        if getattr(options, "flexsort", False)
        else ForceRobot
        if getattr(options, "softbench", False)
        else SortingRobot
        if getattr(options, "sorting", False)
        else Robot
    )
    if options.cmd == "sim" and options.scene in softcourse.SCENES:
        if (
            options.isaac
            or options.engine == "isaac"
            or options.version
            or options.seed not in (None, 42, 43)
        ):
            parser.error(
                "Les exercices de préhension utilisent MuJoCo, sans --version, graine 42 ou 43."
            )
        from .launch import directory
        from .softcourse.development import serve as serve_course

        pilot_folder = directory(options.runs)
        print(pilot_folder, flush=True)
        serve_course(
            pilot_folder,
            options.port,
            options.level,
            options.headless,
            softcourse.SCENES[options.scene],
            options.seed or 42,
        )
        return
    if options.cmd == "sim" and options.scene == SOFT:
        if (
            options.isaac
            or options.engine == "isaac"
            or options.version
            or options.seed is not None
        ):
            parser.error("Le banc de préhension utilise MuJoCo, sans version ni graine.")
        from .launch import directory
        from .softbench.development import serve as serve_force

        pilot_folder = directory(options.runs)
        print(pilot_folder, flush=True)
        serve_force(pilot_folder, options.port, options.level, options.headless)
        return
    if options.cmd == "sim" and options.scene == flexsort.MISSION.scene:
        if (
            options.isaac
            or options.engine == "isaac"
            or options.version
            or options.seed not in (None, 42)
        ):
            parser.error("Le convoyeur mixte utilise MuJoCo, sans --version, graine 42.")
        from .flexsort.development import serve as serve_flexsort
        from .launch import directory

        pilot_folder = directory(options.runs)
        print(pilot_folder, flush=True)
        serve_flexsort(pilot_folder, 42, options.port, options.level, options.headless)
        return
    if options.cmd == "sim" and options.scene == SORTING.scene:
        if (
            options.version not in (None, PILOT)
            or options.isaac
            or options.engine == "isaac"
            or options.seed not in (None, 42)
        ):
            parser.error("Le tri v5-dev utilise MuJoCo et la graine 42.")
        from .launch import directory
        from .sorting.development import serve as serve_sorting

        pilot_folder = directory(options.runs)
        print(pilot_folder, flush=True)
        serve_sorting(pilot_folder, 42, options.port, options.level, options.headless)
        return
    if options.cmd == "sim" and (options.version == PILOT or options.scene == WEEDING.scene):
        if (
            options.version not in (None, PILOT)
            or options.scene != WEEDING.scene
            or options.isaac
            or options.engine == "isaac"
            or options.seed not in (None, 42, 43)
        ):
            parser.error("Le pilote v5-dev utilise v5-weeding, MuJoCo et la graine 42 ou 43.")
        from .launch import directory
        from .v5.development import serve as serve_field

        pilot_folder = directory(options.runs)
        print(pilot_folder, flush=True)
        serve_field(pilot_folder, options.seed or 42, options.port, options.level, options.headless)
        return
    if options.cmd in ("native", "bench", "sim") and options.seed is None:
        options.seed = 42 if getattr(options, "version", None) in ("v4.2", "v4.3") else 0
    if options.cmd == "bench" and options.version in ("v4.2", "v4.3") and options.repeat != 1:
        parser.error("Parcours standard : une seule graine par lancement, --repeat 1.")
    if options.cmd == "reference":
        reference.launch(options)
        return
    if options.cmd in ("sim", "bench", "native", "tutorial"):
        if options.cmd == "tutorial":
            options.engine = "isaac"
        elif options.engine is None:
            options.engine = "isaac" if options.isaac else "mujoco"
        if options.engine == "mujoco" and options.isaac:
            parser.error("--engine mujoco est incompatible avec --isaac")
        if options.engine == "isaac" and not options.isaac:
            if not (root := os.getenv("ISAAC_ROOT")):
                parser.error("Indiquer --isaac ou ISAAC_ROOT (installation binaire Isaac Sim 6.2)")
            options.isaac = Path(root)
    targets = getattr(options, "missions", [getattr(options, "mission", 0)])
    latest = getattr(options, "version", "v2") in ("v4", "v4.1", "v4.2", "v4.3")
    v32 = getattr(options, "version", "v2") == "v3.2"
    v3 = (
        latest
        or v32
        or getattr(options, "version", "v2") == "v3"
        or getattr(options, "scene", "") in (*NEW_SCENES, protocol32.SCENE, *v4.SCENES, *v41.SCENES)
    )
    if not v3 and any(n > 20 for n in targets):
        parser.error("Indiquer --version v3, v3.2, v4, v4.1, v4.2 ou v4.3 pour cette mission")
    if v3 and options.cmd != "missions":
        if (
            getattr(options, "engine", "mujoco") != "mujoco"
            or options.seed not in (42, 43)
            or options.seed + getattr(options, "repeat", 1) > 44
        ):
            parser.error("Les versions v3 et v4 requièrent MuJoCo et --seed 42 ou 43")
    elif any(n > 10 for n in targets) or getattr(options, "scene", "") in CHALLENGES:
        if getattr(options, "engine", "mujoco") != "mujoco":
            parser.error("Les scènes 11 à 20 nécessitent MuJoCo")
        if options.seed not in (42, 43) or options.seed + getattr(options, "repeat", 1) > 44:
            parser.error("Variantes fixes des scènes 11 à 20, utiliser --seed 42 ou 43")
        if 20 in targets and targets[-1] != 20:
            parser.error("Le rangement de la chambre termine la série")
    match options.cmd:
        case "qualify":
            if options.repeat < 1:
                parser.error("--repeat doit être positif")
            directory_tests = Path("tests")
            if not (directory_tests / "test_challenges.py").is_file():
                parser.error("Lancer qualify depuis la racine du dépôt RoboBench")
            if options.suite != "core":
                from .mj.assets import verified

                verified()
            selectors = {
                "core": "not physics and not mujoco",
                "physics": "mujoco",
                "all": "not physics",
            }
            env = os.environ.copy()
            env["ROBOBENCH_TOLERANCE"] = "1" if options.tolerance else "0"
            for attempt in range(options.repeat):
                print(f"Qualification locale {attempt + 1}/{options.repeat}", flush=True)
                result = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "pytest",
                        "tests",
                        "-q",
                        "-rs",
                        "--tb=short",
                        "-m",
                        selectors[options.suite],
                    ],
                    env=env,
                )
                if result.returncode:
                    raise SystemExit(result.returncode)
        case "doctor":
            doctor()
        case "assets":
            from .mj.assets import fetch

            print(fetch())
        case "demo":
            from .launch import directory
            from .mj.demo import run as run_demo

            folder = directory(options.runs)
            print(folder, flush=True)
            run_demo(folder, options.headless)
        case "export":
            from .scenes import export_usd

            export_usd(options.out, options.scene, options.seed)
        case "tutorial":
            from .isaac.tutorial import run

            run(options.isaac, options.controller)
        case "sim":
            from .launch import develop, directory, hardware

            if options.version in ("v4.2", "v4.3") and options.scene not in {
                t.scene for t in v42.CATALOG.values()
            }:
                parser.error("Scène hors du catalogue standard.")
            folder = directory(options.runs)
            print(folder, flush=True)
            develop(
                options.isaac,
                folder,
                dict(
                    **hardware(options.engine),
                    experiment=False,
                    protocol=options.version,
                    scene=options.scene,
                    seed=options.seed,
                    headless=options.headless,
                    level=options.level,
                    port=options.port,
                    agent="development",
                    tools=catalog(options.level),
                ),
            )
        case "mcp":
            from .mcp_server import run as serve

            asyncio.run(serve(endpoint(Client(options.port), options.level)))
        case "astra" | "codex":
            from .codex_trial import run as codex_trial

            codex_trial(
                options.runs,
                options.mission,
                options.seed,
                options.level,
                model=options.model,
                version=options.version,
                effort=options.effort,
                record_poses=options.record_poses,
            )
        case "native":
            from .mcp_server import run as serve_trial
            from .native import Trial

            trial = Trial(
                options.isaac,
                options.runs,
                options.mission,
                options.seed,
                options.level,
                options.agent,
                options.model,
                options.provider,
                run_id=options.run_id,
                version=options.version,
                record_poses=options.record_poses,
                effort=options.effort,
                engine=options.engine,
            )
            try:
                asyncio.run(serve_trial(trial))
            finally:
                trial.close()
        case "call":
            print(
                json.dumps(
                    endpoint(Client(options.port), options.level).call(
                        options.name, json.loads(options.args)
                    )
                )
            )
        case "missions":
            for n, m in (
                {**v43.CATALOG, 30: WEEDING, **softcourse.MISSIONS, 34: flexsort.MISSION}
                if options.version == softcourse.VERSION
                else {30: WEEDING, 31: SORTING}
                if options.version == PILOT
                else v43.CATALOG
                if options.version == "v4.3"
                else v42.CATALOG
                if options.version == "v4.2"
                else v41.CATALOG
                if options.version == "v4.1"
                else v4.CATALOG
                if latest
                else protocol32.CATALOG
                if v32
                else CATALOG
                if v3
                else MISSIONS
            ).items():
                print(f"{n}. {m.prompt} ({m.max_actions} actions, {m.max_seconds} s)")
        case "scores" | "archive":
            from .science.archive import Archive, collect
            from .science.scorecard import render, write

            try:
                if options.cmd == "archive":
                    bundle = collect(
                        options.runs,
                        options.seeds,
                        options.repeat,
                        options.date,
                        options.revision,
                        version=options.version,
                    )
                    files = render([bundle])
                    files["trials.json"] = bundle.model_dump_json(indent=2) + "\n"
                    write(options.out, files)
                else:
                    archives = [
                        Archive.model_validate_json(path.read_bytes()) for path in options.input
                    ]
                    write(options.out, render(archives), options.check)
            except (OSError, ValueError, TypeError, KeyError) as exc:
                parser.error(str(exc))
            print(options.out / "README.md")
        case "report":
            from .science import report

            report(options.runs, options.out)
        case "bench":
            from .benchmark import experiment
            from .launch import command
            from .providers import load

            command(options.isaac, options.engine)
            if options.repeat < 1:
                parser.error("--repeat doit être positif")
            models = [load(options.config, k) for k in options.profiles]
            if any(not m.settings["local"] for m in models) and not (
                options.allow_remote and options.max_requests and options.max_requests > 0
            ):
                parser.error("Profil distant : fournir --allow-remote et --max-requests par essai")
            for mission in options.missions:
                for seed in range(options.seed, options.seed + options.repeat):
                    for model in models:
                        print(
                            experiment(
                                options.isaac,
                                options.runs,
                                model,
                                mission,
                                seed,
                                options.level,
                                options.max_requests,
                                options.allow_remote,
                                version=options.version,
                                engine=options.engine,
                            ),
                            flush=True,
                        )


if __name__ == "__main__":
    main()
