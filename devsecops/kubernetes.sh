#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -z "${KUBE_CONFIG:-}" ]]; then
  echo "ERROR: KUBE_CONFIG secret is not configured in GitHub Actions." >&2
  echo "Add the complete kubeconfig contents as repository secret KUBE_CONFIG." >&2
  exit 1
fi
umask 077
mkdir -p ~/.kube
printf '%s' "$KUBE_CONFIG" > ~/.kube/config
IMAGE="ghcr.io/${GITHUB_REPOSITORY,,}"
sed -e "s|BACKEND_IMAGE|$IMAGE/backend:$GITHUB_SHA|g" -e "s|FRONTEND_IMAGE|$IMAGE/frontend:$GITHUB_SHA|g" kubernetes/app.yaml | kubectl apply -f -


