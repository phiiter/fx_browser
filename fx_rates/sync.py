# Copyright (c) 2026 Petteri Silvanto
"""Shared daily-rate synchronization workflow."""

from datetime import date, timedelta
from pathlib import Path

from . import START_DATE
from .database import initialize_database, latest_rate_date, upsert_rates
from .ingest import RateObservation, fetch_rates


def sync_rates(
    database: Path, *, backfill: bool = False
) -> tuple[date, list[RateObservation], int]:
    initialize_database(database)
    latest = latest_rate_date(database)
    if (
        backfill or latest is None
    ):  # run backfill if requested or if no rates are stored yet
        start_date = date.fromisoformat(START_DATE)
    else:
        start_date = max(
            date.fromisoformat(START_DATE),
            date.fromisoformat(latest) - timedelta(days=7),
        )

    observations = fetch_rates(start_date)
    written = upsert_rates(database, observations)
    return start_date, observations, written
