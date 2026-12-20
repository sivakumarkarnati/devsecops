#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
echo "IMAGE=ghcr.io/${GITHUB_REPOSITORY,,}" >> "$GITHUB_ENV"
docker build -t ecocollect-backend:${GITHUB_SHA} backend
docker build -t ecocollect-frontend:${GITHUB_SHA} frontend

