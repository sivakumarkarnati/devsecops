#!/usr/bin/env bash
# Stage 7 - Kubernetes deployment.
set -euo pipefail
cd "$(dirname "$0")/.."
NS=ecocollect
IMAGE="ghcr.io/${GITHUB_REPOSITORY,,}"

echo "Using configured Kubernetes context"

source devsecops/kubernetes-configure.sh

kubectl create namespace "$NS" --dry-run=client -o yaml | kubectl apply -f -

validate_database_url() {
  local url="$1"
  local scheme
  scheme="${url%%:*}"

  case "$scheme" in
    sqlite|postgresql|postgresql+psycopg)
      ;;
    postgres)
      echo "DATABASE_URL PostgreSQL URLs must use postgresql:// or postgresql+psycopg://." >&2
      return 1
      ;;
    mongodb|mongodb+srv)
      echo "DATABASE_URL uses MongoDB, but this application uses Flask-SQLAlchemy. Use a PostgreSQL URL such as postgresql+psycopg://USER:PASSWORD@HOST:5432/DB." >&2
      return 1
      ;;
    *)
      echo "DATABASE_URL has unsupported URL scheme '$scheme'. Use sqlite or PostgreSQL." >&2
      return 1
      ;;
  esac
}

if [ -n "${DATABASE_URL:-}" ] && [ -n "${JWT_SECRET_KEY:-}" ]; then
  validate_database_url "$DATABASE_URL"
  kubectl -n "$NS" create secret generic ecocollect-secrets \
    --from-literal=DATABASE_URL="$DATABASE_URL" \
    --from-literal=JWT_SECRET_KEY="$JWT_SECRET_KEY" \
    --dry-run=client -o yaml | kubectl apply -f -
elif ! kubectl -n "$NS" get secret ecocollect-secrets >/dev/null 2>&1; then
  echo "Secret ecocollect-secrets is missing. Set DATABASE_URL and JWT_SECRET_KEY GitHub secrets or create it manually." >&2
  exit 1
else
  existing_database_url=$(kubectl -n "$NS" get secret ecocollect-secrets -o jsonpath='{.data.DATABASE_URL}' | base64 --decode)
  validate_database_url "$existing_database_url"
fi

if [ -n "${GHCR_USERNAME:-}" ] && [ -n "${GHCR_TOKEN:-}" ]; then
  kubectl -n "$NS" create secret docker-registry ghcr-pull-secret \
    --docker-server=ghcr.io \
    --docker-username="$GHCR_USERNAME" \
    --docker-password="$GHCR_TOKEN" \
    --dry-run=client -o yaml | kubectl apply -f -
elif [ -n "${GHCR_USERNAME:-}" ] || [ -n "${GHCR_TOKEN:-}" ]; then
  echo "Both GHCR_USERNAME and GHCR_TOKEN must be set to configure registry access." >&2
  exit 1
elif ! kubectl -n "$NS" get secret ghcr-pull-secret >/dev/null 2>&1; then
  echo "Secret ghcr-pull-secret is missing. Set GHCR_USERNAME and GHCR_TOKEN or create it manually." >&2
  exit 1
fi

render() {
  sed -e "s|BACKEND_IMAGE:1.0.0|${IMAGE}-backend:$GITHUB_SHA|g" \
      -e "s|FRONTEND_IMAGE:1.0.0|${IMAGE}-frontend:$GITHUB_SHA|g" "$1"
}

# Initialise / seed the database (idempotent) before rolling out the new version.
kubectl -n "$NS" delete job db-init --ignore-not-found
render kubernetes/db-init.yaml | kubectl apply -f -

wait_for_db_init() {
  local deadline=$((SECONDS + 600))
  local status succeeded failed

  while (( SECONDS < deadline )); do
    if status=$(kubectl -n "$NS" get job db-init \
      -o jsonpath='{.status.succeeded} {.status.failed}' --request-timeout=15s 2>&1); then
      read -r succeeded failed <<< "$status" || true
      succeeded=${succeeded:-0}
      failed=${failed:-0}

      if [[ "$succeeded" =~ ^[0-9]+$ ]] && (( succeeded > 0 )); then
        return 0
      fi
      if [[ "$failed" =~ ^[0-9]+$ ]] && (( failed >= 3 )); then
        echo "Database initialization job exhausted its retries." >&2
        break
      fi
    else
      echo "Kubernetes API temporarily unavailable while checking db-init: $status" >&2
    fi

    sleep 5
  done

  echo "Database initialization did not complete. Collecting job diagnostics." >&2
  kubectl -n "$NS" describe job db-init --request-timeout=15s || true
  kubectl -n "$NS" get pods -l job-name=db-init -o wide --request-timeout=15s || true
  kubectl -n "$NS" logs job/db-init --all-containers=true --request-timeout=15s || true
  return 1
}

wait_for_db_init

render kubernetes/app.yaml | kubectl apply -f -
kubectl apply -f kubernetes/hpa.yaml
