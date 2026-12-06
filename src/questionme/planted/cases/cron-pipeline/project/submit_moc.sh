#!/usr/bin/env bash
set -euo pipefail
cd /srv/eod-jobs

.venv/bin/python -m eod.orders --targets out/targets.csv

echo "$(date -u +%FT%TZ) moc orders sent"
