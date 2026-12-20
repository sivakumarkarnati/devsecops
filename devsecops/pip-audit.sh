#!/usr/bin/env bash
# Stage 4a - Python dependency scan (pip-audit). Fails on any known vulnerability.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p reports
pip-audit -r backend/requirements.txt --format json --output reports/pip-audit.json
echo "pip-audit: no known vulnerabilities"
