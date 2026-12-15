#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
kubectl -n ecocollect rollout status deployment/backend --timeout=180s
kubectl -n ecocollect rollout status deployment/frontend --timeout=180s
kubectl -n ecocollect get pods,services
