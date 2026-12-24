#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
DOCKER_CONFIG="$(mktemp -d)"
export DOCKER_CONFIG
trap 'rm -f "$DOCKER_CONFIG/config.json"; rmdir "$DOCKER_CONFIG"' EXIT
echo "$GHCR_TOKEN" | docker login ghcr.io -u "$GHCR_USERNAME" --password-stdin
for part in backend frontend; do
  docker tag "ecocollect-$part:$IMAGE_TAG" "${IMAGE}-$part:$IMAGE_TAG"
  docker push "${IMAGE}-$part:$IMAGE_TAG"
done
