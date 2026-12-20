#!/usr/bin/env bash
# Stage 3 - Static security analysis (Bandit). Fails on medium+ severity findings.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p reports
bandit -r backend -x backend/tests,backend/.venv -ll -f json -o reports/bandit.json
echo "Bandit: no medium/high severity issues"
