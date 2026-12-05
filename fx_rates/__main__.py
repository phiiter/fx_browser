# Copyright (c) 2026 Petteri Silvanto
"""Command-line entry point for the FX rate importer."""

import argparse
from pathlib import Path

from .database import DEFAULT_DATABASE
from .sync import sync_rates


def main() -> int:
    parser = argparse.ArgumentParser(description="Import daily FX rates from the ECB")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("backfill", "sync"):
        command = commands.add_parser(name)
        command.add_argument(
            "--database",
            type=Path,
            default=DEFAULT_DATABASE,
            help=f"SQLite database path (default: {DEFAULT_DATABASE})",
        )
    args = parser.parse_args()

    start_date, observations, written = sync_rates(
        args.database, backfill=args.command == "backfill"
    )
    print(
        f"Loaded {written} ECB observations from {start_date} "
        f"through {max(obs.rate_date for obs in observations)} "
        f"into {args.database}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
