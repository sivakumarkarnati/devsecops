#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p reports
test -n "$SAFETY_API_KEY"
safety --key "$SAFETY_API_KEY" scan --target backend --output json > reports/safety.json

