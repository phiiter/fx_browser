# Copyright (c) 2026 Petteri Silvanto
"""ECB SDMX CSV retrieval and validation."""

import csv
import io
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from . import CURRENCIES, ECB_DATA_URL


# create an immutable data container class for rates
@dataclass(frozen=True)
class RateObservation:
    rate_date: date
    currency: str
    rate: float


def build_request_url(start_date: date) -> str:
    series_key = f"D.{'+'.join(CURRENCIES)}.EUR.SP00.A"
    query = urlencode({"startPeriod": start_date.isoformat(), "format": "csvdata"})
    return f"{ECB_DATA_URL}/{series_key}?{query}"


def parse_ecb_csv(csv_text: str, start_date: date) -> list[RateObservation]:
    reader = csv.DictReader(io.StringIO(csv_text))
    required_columns = {
        "FREQ",
        "CURRENCY",
        "CURRENCY_DENOM",
        "EXR_TYPE",
        "EXR_SUFFIX",
        "TIME_PERIOD",
        "OBS_VALUE",
    }
    if reader.fieldnames is None or not required_columns.issubset(reader.fieldnames):
        raise ValueError("ECB response is missing required CSV columns")

    observations: list[RateObservation] = []
    seen: set[tuple[date, str]] = set()
    for row in reader:
        currency = row["CURRENCY"]
        if (
            row["FREQ"] != "D"
            or row["CURRENCY_DENOM"] != "EUR"
            or row["EXR_TYPE"] != "SP00"
            or row["EXR_SUFFIX"] != "A"
            or currency not in CURRENCIES
        ):
            raise ValueError(f"Unexpected ECB series dimensions: {row}")

        try:
            rate_date = date.fromisoformat(row["TIME_PERIOD"])
        except ValueError as error:
            raise ValueError(
                f"Invalid ECB observation date: {row['TIME_PERIOD']}"
            ) from error
        if rate_date.isoformat() != row["TIME_PERIOD"] or rate_date < start_date:
            raise ValueError(f"Unexpected ECB observation date: {row['TIME_PERIOD']}")

        raw_rate = row["OBS_VALUE"]
        if not raw_rate:
            continue
        try:
            decimal_rate = Decimal(raw_rate)
        except InvalidOperation as error:
            raise ValueError(f"Invalid ECB rate: {raw_rate}") from error
        if not decimal_rate.is_finite() or decimal_rate <= 0:
            raise ValueError(f"Invalid ECB rate: {raw_rate}")

        observation_key = (rate_date, currency)
        if observation_key in seen:
            raise ValueError(f"Duplicate ECB observation: {rate_date} {currency}")
        seen.add(observation_key)
        observations.append(RateObservation(rate_date, currency, float(decimal_rate)))
    return observations


def fetch_rates(start_date: date) -> list[RateObservation]:
    request = Request(
        build_request_url(start_date),
        headers={
            "Accept": "text/csv",
            "User-Agent": "fx_browser/1.0",
        },
    )
    for attempt in range(4):
        try:
            with urlopen(request, timeout=60) as response:
                csv_text = response.read().decode("utf-8-sig")
            break
        except HTTPError as error:
            if error.code not in {429, 500, 502, 503, 504} or attempt == 3:
                error.close()
                raise
            error.close()
        except (URLError, TimeoutError):
            if attempt == 3:
                raise
        sleep(2**attempt)
    else:
        raise RuntimeError("Unable to retrieve ECB data")

    observations = parse_ecb_csv(csv_text, start_date)
    if not observations:
        raise RuntimeError(f"ECB returned no daily rates from {start_date}")
    return observations
