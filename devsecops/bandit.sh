#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p reports
bandit -r backend/app.py -ll -f json -o reports/bandit.json
