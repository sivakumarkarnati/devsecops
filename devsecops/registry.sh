#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
echo "$GH_TOKEN" | docker login ghcr.io -u "$GITHUB_ACTOR" --password-stdin
for part in backend frontend; do
  docker tag "ecocollect-$part:$GITHUB_SHA" "$IMAGE/$part:$GITHUB_SHA"
  docker push "$IMAGE/$part:$GITHUB_SHA"
done

