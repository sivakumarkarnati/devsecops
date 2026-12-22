#!/usr/bin/env bash
# Stage 4a - Python dependency scan (pip-audit). Fails on any known vulnerability.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p reports
report=reports/pip-audit.json
status=0
pip-audit -r backend/requirements.txt --format json > "$report" || status=$?
if (( status != 0 )); then
  if [[ -s "$report" ]]; then
    python - "$report" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as report:
    for package in json.load(report)["dependencies"]:
        for issue in package["vulns"]:
            fixes = ", ".join(issue["fix_versions"]) or "none listed"
            print(f"{package['name']} {package['version']} | {issue['id']} | fixed versions: {fixes}")
PY
  fi
  exit "$status"
fi
echo "pip-audit: no known vulnerabilities"
