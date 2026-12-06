#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
DAY="${1:-$(TZ=America/New_York date +%F)}"
exec .venv/bin/python -m nightly.ingest --date "$DAY"
