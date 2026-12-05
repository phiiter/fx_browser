"""Command-line entry point for the FX rate importer."""

import argparse
import os
from datetime import date, timedelta
from pathlib import Path

from . import START_DATE
from .database import initialize_database, latest_rate_date, upsert_rates
from .ingest import fetch_rates


DEFAULT_DATABASE = Path(
    os.environ.get("FX_RATES_DB", "data/fx_rates.sqlite3")  # try to use env var, otherwise default to data/fx_rates.sqlite3
)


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

    initialize_database(args.database)
    latest_rate_dt = latest_rate_date(args.database) # use this to determine if the db is empty
    if args.command == "backfill" or latest_rate_dt is None: # backfill or empty db
        start_date = date.fromisoformat(START_DATE)
    else: # sync
        start_date = max(
            date.fromisoformat(START_DATE),
            date.fromisoformat(latest_rate_dt) - timedelta(days=7), # backfill 7 days to catch any ECB's late revisions
        )

    observations = fetch_rates(start_date)
    written = upsert_rates(args.database, observations) # returns the number of rows written to the database
    print(
        f"Loaded {written} ECB observations from {start_date} "
        f"through {max(obs.rate_date for obs in observations)} "
        f"into {args.database}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
