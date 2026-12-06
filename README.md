<!-- Copyright (c) 2026 Petteri Silvanto -->

# ECB Daily FX Rates

This project fetches daily euro reference exchange rates from the European
Central Bank (ECB). The command-line importer uses only the Python standard
library and stores observations in SQLite. The optional Streamlit web interface
provides a rate lookup, currency converter, and history chart.

Rates are stored as units of quote currency per EUR for NOK, SEK, PLN, RON,
DKK, CZK, and JPY. The supported currencies are listed in
`fx_rates/__init__.py`. New currencies can be added simply by appending them to the list, however, deleting the db file is recommended to force a complete history rebuild (backfill). 

Python 3.10 or later is required. The importer needs an internet connection to
retrieve data from the ECB. Streamlit is required only for the web interface.

## Web Interface

Create a virtual environment and install the web dependency from the repository
root:

```sh
python3 -m venv .venv
```

Activate it using the command for your shell:

```sh
# Bash or Zsh
source .venv/bin/activate

# Fish
source .venv/bin/activate.fish
```

Then install dependencies and start the app:

```sh
python -m pip install -r requirements.txt
python -m streamlit run fx_rates/app.py
```

The app syncs rates from the ECB when it starts and displays a spinner while
syncing. Choose a base currency, quote currency, and date to see the rate and
convert an amount. For non-EUR pairs, the app calculates the cross rate via EUR.
If the selected date has no observation, it shows the latest prior available
rate. The history chart shows the selected currency pair.

## Command-Line Importer

Run an initial historical load from the repository root:

```sh
python -m fx_rates backfill
```

This fetches observations from 2020-01-01 onward and upserts them into
`data/fx_rates.sqlite3`. The database directory is created automatically.

For subsequent updates, run:

```sh
python -m fx_rates sync
```

An incremental sync re-fetches a seven-day overlap before the latest stored
date, then inserts or updates observations. This picks up recent gaps and ECB
revisions. If the database is empty, sync starts from 2020-01-01. Both commands
are safe to run repeatedly.

The database defaults to `data/fx_rates.sqlite3`. Set `FX_RATES_DB` or pass
`--database` to use another path:

```sh
FX_RATES_DB=/path/to/rates.sqlite3 python -m fx_rates sync
python -m fx_rates backfill --database /path/to/rates.sqlite3
```

## Scheduled Updates

The included cron example runs a sync at 3:00 AM Europe/Oslo. Replace
`/ABSOLUTE/PATH/TO/fx_browser` in `deploy/fx-rates.cron` with the repository's
absolute path and install the entry in your crontab. The cron implementation
must support `CRON_TZ` (for example, Cronie); otherwise configure the cron host
to use Europe/Oslo time.

`scripts/run_nightly.sh` runs the importer from the repository root and appends
standard output and errors to `logs/fx_rates.log`. It uses `python3` from
`PATH` by default. To select a virtual-environment interpreter, set
`FX_RATES_PYTHON` in the crontab:

```cron
FX_RATES_PYTHON=/absolute/path/to/venv/bin/python
```

## Database and Data Source

The SQLite table `fact_daily_fx_rate` stores one row per date, base currency,
and quote currency. The base is EUR; the primary key prevents duplicate rows.
Each row includes the ECB rate, source, and retrieval timestamp. Non-business
days have no ECB observation.

The importer uses the ECB SDMX REST API's `EXR` dataflow and daily (`D`)
`SP00.A` reference-rate series. See the
[ECB API tips](https://data.ecb.europa.eu/help/api/useful-tips) for details.
