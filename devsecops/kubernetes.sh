#!/usr/bin/env bash
# Stage 7 - Kubernetes deployment.
set -euo pipefail
cd "$(dirname "$0")/.."
NS=ecocollect
IMAGE="ghcr.io/${GITHUB_REPOSITORY,,}"

test -n "${KUBE_CONFIG:-}" || { echo "KUBE_CONFIG secret is not set" >&2; exit 1; }
umask 077
mkdir -p ~/.kube
# Accept raw kubeconfig YAML or a base64-encoded one.
if printf '%s' "$KUBE_CONFIG" | grep -q '^apiVersion:'; then
  printf '%s\n' "$KUBE_CONFIG" > ~/.kube/config
else
  printf '%s' "$KUBE_CONFIG" | base64 -d > ~/.kube/config
fi

kubectl create namespace "$NS" --dry-run=client -o yaml | kubectl apply -f -

if [ -n "${DATABASE_URL:-}" ] && [ -n "${JWT_SECRET_KEY:-}" ]; then
  kubectl -n "$NS" create secret generic ecocollect-secrets \
    --from-literal=DATABASE_URL="$DATABASE_URL" \
    --from-literal=JWT_SECRET_KEY="$JWT_SECRET_KEY" \
    --dry-run=client -o yaml | kubectl apply -f -
elif ! kubectl -n "$NS" get secret ecocollect-secrets >/dev/null 2>&1; then
  echo "Secret ecocollect-secrets is missing. Set DATABASE_URL and JWT_SECRET_KEY GitHub secrets or create it manually." >&2
  exit 1
fi

render() {
  sed -e "s|BACKEND_IMAGE:1.0.0|$IMAGE/backend:$GITHUB_SHA|g" \
      -e "s|FRONTEND_IMAGE:1.0.0|$IMAGE/frontend:$GITHUB_SHA|g" "$1"
}

# Initialise / seed the database (idempotent) before rolling out the new version.
kubectl -n "$NS" delete job db-init --ignore-not-found
render kubernetes/db-init.yaml | kubectl apply -f -
if ! kubectl -n "$NS" wait --for=condition=complete job/db-init --timeout=180s; then
  kubectl -n "$NS" logs job/db-init || true
  exit 1
fi

render kubernetes/app.yaml | kubectl apply -f -
kubectl apply -f kubernetes/hpa.yaml
