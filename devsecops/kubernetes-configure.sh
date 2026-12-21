#!/usr/bin/env bash
# Configure kubectl from a repository secret or from the local Docker Desktop context.
set -euo pipefail

cd "$(dirname "$0")/.."

KUBE_DIR="${KUBECONFIG_DIR:-$HOME/.kube}"
mkdir -p "$KUBE_DIR"
KUBE_FILE="$KUBE_DIR/config"

if [ -n "${KUBE_CONFIG:-}" ]; then
  if printf '%s' "$KUBE_CONFIG" | grep -qE '(^|[[:space:]])apiVersion:[[:space:]]'; then
    printf '%s' "$KUBE_CONFIG" > "$KUBE_FILE"
  else
    tmp_config="${KUBE_FILE}.tmp"
    if printf '%s' "$KUBE_CONFIG" | tr -d '\r\n ' | base64 --decode > "$tmp_config" 2>/dev/null \
      && grep -qE '(^|[[:space:]])apiVersion:[[:space:]]' "$tmp_config"; then
      mv "$tmp_config" "$KUBE_FILE"
    else
      rm -f "$tmp_config"
      echo "KUBE_CONFIG is neither valid kubeconfig YAML nor valid base64-encoded kubeconfig data." >&2
      exit 1
    fi
  fi
  export KUBECONFIG="$KUBE_FILE"
fi

if [ -n "${KUBE_CONTEXT:-}" ]; then
  kubectl config use-context "$KUBE_CONTEXT"
elif [ -n "${KUBE_CONFIG:-}" ]; then
  current_context=$(kubectl config current-context 2>/dev/null || true)
  if [ -z "$current_context" ]; then
    echo "The supplied kubeconfig has no current context. Set the KUBE_CONTEXT variable." >&2
    exit 1
  fi
elif kubectl config get-contexts -o name 2>/dev/null | grep -Fxq docker-desktop; then
  kubectl config use-context docker-desktop
else
  current_context=$(kubectl config current-context 2>/dev/null || true)
  if [ -z "$current_context" ]; then
    echo "No Kubernetes context is configured. Set the KUBE_CONFIG secret and optionally the KUBE_CONTEXT variable." >&2
    exit 1
  fi
fi

kubectl get nodes
