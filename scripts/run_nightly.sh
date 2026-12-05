#!/bin/sh
# Copyright (c) 2026 Petteri Silvanto
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_DIR=$(dirname -- "$SCRIPT_DIR")
cd "$PROJECT_DIR"
mkdir -p "$PROJECT_DIR/logs"
exec "${FX_RATES_PYTHON:-python3}" -m fx_rates sync "$@" \
    >> "$PROJECT_DIR/logs/fx_rates.log" 2>&1
