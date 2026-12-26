#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
mkdir -p reports
cd frontend

npm audit --registry=https://registry.npmjs.org --package-lock-only --audit-level=high --json > ../reports/npm-audit.json

echo "npm audit: no high/critical vulnerabilities"
