#!/usr/bin/env bash
# Stage 4c - required Safety scan.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p reports
if [ -z "${SAFETY_API_KEY:-}" ]; then
  echo "ERROR: SAFETY_API_KEY is required for the Safety scan" >&2
  exit 1
fi
safety --key "$SAFETY_API_KEY" scan --target backend --output json > reports/safety.json
