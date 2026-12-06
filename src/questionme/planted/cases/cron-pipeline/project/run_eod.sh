#!/usr/bin/env bash
set -euo pipefail
cd /srv/eod-jobs

DAY=$(date -u +%F)

.venv/bin/python -m eod.fetch --date "$DAY"
.venv/bin/python -m eod.signals --date "$DAY"

echo "$(date -u +%FT%TZ) eod done for $DAY"
