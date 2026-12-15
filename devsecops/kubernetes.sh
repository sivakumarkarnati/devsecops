#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
test -n "$KUBE_CONFIG"
umask 077
mkdir -p ~/.kube
printf '%s' "$KUBE_CONFIG" > ~/.kube/config
IMAGE="ghcr.io/${GITHUB_REPOSITORY,,}"
sed -e "s|BACKEND_IMAGE|$IMAGE/backend:$GITHUB_SHA|g" -e "s|FRONTEND_IMAGE|$IMAGE/frontend:$GITHUB_SHA|g" kubernetes/app.yaml | kubectl apply -f -


