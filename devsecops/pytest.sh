#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p reports
export PYTHONPATH=backend
pytest backend/tests --cov=backend --cov-report=xml:reports/coverage.xml --junitxml=reports/tests.xml
