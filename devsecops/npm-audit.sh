#!/usr/bin/env bash
# Stage 4b - Frontend dependency scan (npm audit). Fails on high/critical findings.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p reports
cd frontend
npm audit --package-lock-only --audit-level=high --json > ../reports/npm-audit.json
echo "npm audit: no high/critical vulnerabilities"
