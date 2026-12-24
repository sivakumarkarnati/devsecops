#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
docker build -t ecocollect-backend:${IMAGE_TAG} backend
docker build -t ecocollect-frontend:${IMAGE_TAG} frontend
