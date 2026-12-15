#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p reports
pip-audit -r backend/requirements.txt --format json --output reports/pip-audit.json
