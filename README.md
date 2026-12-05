<!-- Copyright (c) 2026 Petteri Silvanto -->

# ECB daily FX rates

A dependency-free Python importer for the European Central Bank's daily euro
reference exchange rates. It stores rates for NOK, SEK, PLN, RON, DKK, and CZK
in SQLite as units of the target currency per EUR. 

You can add support for other currencies by adding them to the list in __init__.py. Delete the sqlite file when editing the currencies list to force a full history rebuild.

## Web interface

Create and activate a virtual environment, install Streamlit, and start the
single-page web app from the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run fx_rates/app.py
```

The page can sync ECB rates, look up a rate for a date, convert between any
stored currencies, and chart the historical rate. Rates for dates without an
ECB observation use the latest prior observation. The interface uses the same
`FX_RATES_DB` setting as the command-line importer.

## Initial historical load

Python 3.10 or later is required. From the repository root, run:

```sh
python3 -m fx_rates backfill
```

This fetches all available daily observations from 2020-01-01 onward and
upserts them into `data/fx_rates.sqlite3`. Running it again is safe. The
database directory is created automatically.

To choose a different database, pass `--database /path/to/rates.sqlite3` or set
`FX_RATES_DB`:

```sh
python3 -m fx_rates backfill --database /path/to/rates.sqlite3
```

## Nightly updates

Run an incremental update manually with:

```sh
python3 -m fx_rates sync
```

It re-fetches a 7-day overlap before the newest stored date, so recent gaps and
revisions are picked up safely, then inserts or updates observations. If the
database is empty, it starts from 2020-01-01.

To schedule it for 3:00 AM Europe/Oslo, copy `deploy/fx-rates.cron` into your
crontab after replacing `/ABSOLUTE/PATH/TO/fx_browser` with this repository's
absolute path. The cron implementation must support the `CRON_TZ` variable
(for example, Cronie); if it does not, configure the cron host to use the
Europe/Oslo timezone. The included `scripts/run_nightly.sh` runs from the
repository root and appends output and errors to `logs/fx_rates.log`.

The script uses `python3` from `PATH` by default. To use a virtual environment,
set `FX_RATES_PYTHON` in the crontab to its Python executable, for example:

```cron
FX_RATES_PYTHON=/absolute/path/to/venv/bin/python
```

## SQLite schema

The `fact_daily_fx_rate` table has one row per date, base currency, and quote
currency. Its primary key prevents duplicate observations; `rate` is the ECB
reference rate and `retrieved_at` records when this importer last loaded it.

The importer uses the ECB SDMX RESTful API `EXR` dataflow and daily (`D`) series with the
`SP00.A` reference-rate dimensions. Non-business days have no observation.

You'll find more information on ECB API here: https://data.ecb.europa.eu/help/api/useful-tips

## Tests

Run the standard-library test suite with:

```sh
python3 -m unittest discover -s tests
```
