"""Run NVIDIA's packaged fixed-base test, unmodified and in a fresh process."""

import argparse
import os
import subprocess
from pathlib import Path


def run(root: Path, controller: str = "cumotion") -> None:
    if controller not in {"cumotion", "pink"}:
        raise ValueError(controller)
    root = root.resolve(strict=True)
    python = root / ("python.bat" if os.name == "nt" else "python.sh")
    script = (
        root
        / "standalone_examples/tutorials/manipulation"
        / f"tutorial_9_pick_place_{controller}.py"
    )
    if not script.is_file():
        raise FileNotFoundError(script)
    subprocess.run(
        [str(python), str(script), "--test", "--headless"],
        cwd=root,
        check=True,
        timeout=1200,
        env={
            k: v
            for k, v in os.environ.items()
            if k not in {"VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME"}
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--controller", choices=("cumotion", "pink"), default="cumotion")
    options = parser.parse_args()
    run(options.root, options.controller)
