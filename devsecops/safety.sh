#!/usr/bin/env bash
# Stage 4c (optional) - Safety scan. Runs only when SAFETY_API_KEY is configured.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p reports
if [ -z "${SAFETY_API_KEY:-}" ]; then
  echo "SAFETY_API_KEY not set - skipping optional Safety scan"
  exit 0
fi
safety --key "$SAFETY_API_KEY" scan --target backend --output json > reports/safety.json
