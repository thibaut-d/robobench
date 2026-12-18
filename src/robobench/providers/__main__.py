"""Inspect model visibility via metadata requests only."""

import argparse
import json
from pathlib import Path

from . import ProviderError, load


def main() -> None:
    parser = argparse.ArgumentParser(description="Lire le catalogue sans lancer d'inférence.")
    parser.add_argument("profile")
    parser.add_argument("--config", type=Path, default=Path("config/models.toml"))
    args = parser.parse_args()
    try:
        info = load(args.config, args.profile).metadata()
    except (ProviderError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
