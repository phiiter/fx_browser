"""SQLite persistence for daily FX rate facts."""

import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .ingest import RateObservation


DEFAULT_DATABASE = Path(
    os.environ.get("FX_RATES_DB", "data/fx_rates.sqlite3")
)


SCHEMA = """
CREATE TABLE IF NOT EXISTS fact_daily_fx_rate (
    rate_date TEXT NOT NULL CHECK (
        length(rate_date) = 10 AND date(rate_date) IS NOT NULL
    ),
    base_currency TEXT NOT NULL CHECK (base_currency = 'EUR'),
    quote_currency TEXT NOT NULL CHECK (
        quote_currency IN ('NOK', 'SEK', 'PLN', 'RON', 'DKK', 'CZK')
    ),
    rate REAL NOT NULL CHECK (rate > 0),
    source TEXT NOT NULL CHECK (source = 'ECB'),
    retrieved_at TEXT NOT NULL,
    PRIMARY KEY (rate_date, base_currency, quote_currency)
)
"""


def initialize_database(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as connection:
        with connection:
            connection.execute(SCHEMA)


def latest_rate_date(path: Path) -> str | None:
    if not path.exists():
        return None
    with closing(sqlite3.connect(path)) as connection:
        row = connection.execute(
            "SELECT MAX(rate_date) FROM fact_daily_fx_rate"
        ).fetchone()
    return row[0]


def upsert_rates(path: Path, observations: Iterable[RateObservation]) -> int:
    retrieved_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    values = [
        (
            observation.rate_date.isoformat(),
            "EUR",
            observation.currency,
            observation.rate,
            "ECB",
            retrieved_at,
        )
        for observation in observations
    ]
    if not values:
        return 0

    with closing(sqlite3.connect(path)) as connection:
        with connection:
            connection.executemany(
                """
                INSERT INTO fact_daily_fx_rate (
                    rate_date, base_currency, quote_currency, rate, source,
                    retrieved_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT (rate_date, base_currency, quote_currency)
                DO UPDATE SET
                    rate = excluded.rate,
                    source = excluded.source,
                    retrieved_at = excluded.retrieved_at
                """,
                values,
            )
    return len(values)
