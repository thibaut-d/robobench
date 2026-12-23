"""Build a self-contained offline preview. Open reports/site-local/index.html."""

import argparse
import json
import shutil
from pathlib import Path

from .catalog import missions
from .data import read_series
from .media import REPORTS, inventory

OUT = REPORTS / "site-local"
SOURCE = Path(__file__).parent


def build(library: Path) -> None:
    clips = inventory(OUT, library)
    rows = read_series(clips)
    assets = OUT / "assets"
    track = REPORTS / "revue32" / "7.npz"
    if track.is_file() and not all((assets / f"robot-{i}.webp").is_file() for i in range(24)):
        from .studio import turntable

        turntable(track, assets)
    coffee = REPORTS / "revue42-42" / "22-target.png"
    if coffee.exists():
        shutil.copyfile(coffee, assets / "coffee.png")
    demo = REPORTS / "site-sensors"
    sensors = None
    if (demo / "sensors.json").is_file():
        sensors = json.loads((demo / "sensors.json").read_bytes())
        shutil.copyfile(demo / "mast.png", assets / "mast.png")
    payload = dict(
        missions=missions(clips),
        clips=clips,
        series=rows,
        robot=all((assets / f"robot-{i}.webp").is_file() for i in range(24)),
        coffee=coffee.exists(),
        sensors=sensors,
    )
    data = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    (OUT / "data.js").write_text("const DATA = " + data + ";\n", encoding="utf-8")
    for name in ("index.html", "style.css", "app.js"):
        shutil.copyfile(SOURCE / name, OUT / name)
    print(f"{len(rows)} séries, {len(clips)} films · {OUT.resolve()}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, default=Path("../RoboBench-videos"))
    args = parser.parse_args()
    build(args.library)


if __name__ == "__main__":
    main()
