#!/usr/bin/env bash
# Stages 8-9 - Confirm the application is live, then collect status, logs and health.
set -euo pipefail
cd "$(dirname "$0")/.."
NS=ecocollect
mkdir -p reports
OUT=reports/monitoring.txt
: > "$OUT"

collect_deployment_diagnostics() {
  local deployment="$1"
  echo "=== $deployment rollout diagnostics ===" | tee -a "$OUT"
  kubectl -n "$NS" rollout status "deployment/$deployment" --timeout=180s 2>&1 | tee -a "$OUT" && return 0

  kubectl -n "$NS" describe "deployment/$deployment" --request-timeout=15s 2>&1 | tee -a "$OUT" || true
  kubectl -n "$NS" get pods -l "app=$deployment" -o wide --request-timeout=15s 2>&1 | tee -a "$OUT" || true
  kubectl -n "$NS" get pods -l "app=$deployment" -o yaml --request-timeout=15s 2>&1 | tee -a "$OUT" || true
  kubectl -n "$NS" describe pods -l "app=$deployment" --request-timeout=15s 2>&1 | tee -a "$OUT" || true
  kubectl -n "$NS" logs -l "app=$deployment" --all-containers=true --tail=100 --prefix --request-timeout=15s 2>&1 | tee -a "$OUT" || true
  return 1
}

collect_deployment_diagnostics backend
collect_deployment_diagnostics frontend

{
  echo "=== Pods and services ==="
  kubectl -n "$NS" get pods,services,hpa -o wide
  echo; echo "=== Backend logs (last 50 lines per pod) ==="
  kubectl -n "$NS" logs -l app=backend --tail=50 --prefix || true
  echo; echo "=== Frontend logs (last 50 lines per pod) ==="
  kubectl -n "$NS" logs -l app=frontend --tail=50 --prefix || true
} 2>&1 | tee -a "$OUT"

# Probe through the frontend without sharing a local port with the browser.
# Keep Git Bash from converting the Kubernetes API path into a Windows path.
health_path="/api/v1/namespaces/$NS/services/frontend:8080/proxy/api/health"
for i in $(seq 1 15); do
  if MSYS_NO_PATHCONV=1 kubectl get --raw "$health_path" --request-timeout=10s | tee -a "$OUT"; then
    echo; echo "Application health: OK" | tee -a "$OUT"
    break
  fi
  [ "$i" -eq 15 ] && { echo "Application health check FAILED" | tee -a "$OUT"; exit 1; }
  sleep 2
done

if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  { echo "### Deployment and monitoring"; echo '```'; cat "$OUT"; echo '```'; } >> "$GITHUB_STEP_SUMMARY"
fi
