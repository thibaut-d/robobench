"""Course ordering is independent of historical capture identifiers."""

import argparse
from pathlib import Path

from robobench.launch import directory
from robobench.v3.__main__ import dump

from . import MISSIONS, VERSION
from .record import run


def launch(args: argparse.Namespace) -> None:
    ids = args.mission or list(MISSIONS)
    if (
        len(set(ids)) != len(ids)
        or set(ids) - set(range(30, 35))
        or (34 in ids and args.seed != 42)
    ):
        raise SystemExit("Choisir 30 à 34 sans doublon. Le convoyeur demande la graine 42.")
    out = args.out or directory(Path("reports") / VERSION)
    if out.exists() and any(out.iterdir()):
        raise SystemExit("Choisir un nouveau dossier.")
    out.mkdir(parents=True, exist_ok=True)
    print(out.resolve(), flush=True)
    results = []
    for n in ids:
        folder = out / str(n)
        if n in MISSIONS:
            data = run(n, args.seed, folder, args.images)
        else:
            from robobench.flexsort.record import run as conveyor
            from robobench.v5.record import run as weeding

            data = (conveyor if n == 34 else weeding)(args.seed, folder, args.images)
        results.append(
            dict(
                number=n,
                source_version=VERSION if n != 30 else "v5-dev",
                source_number=n,
                success=data["success"],
            )
        )
        (out / "index.json").write_text(
            dump(dict(version=VERSION, seed=args.seed, results=results)), "utf8"
        )
    if not all(r["success"] for r in results):
        raise SystemExit(1)
