#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p reports
status=0
for part in backend frontend; do
  report="reports/trivy-$part.json"
  trivy image --timeout 30m --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 \
    --format json --output "$report" "ecocollect-$part:$IMAGE_TAG" || status=1
  if [[ -s "$report" ]]; then
    echo "$part findings"
    jq -r '[.Results[]?.Vulnerabilities[]?] |
      "Total HIGH/CRITICAL: \(length)", (.[] |
      "\(.Severity) \(.VulnerabilityID) \(.PkgName) \(.InstalledVersion) -> \(.FixedVersion)")' "$report"
  fi
done
exit "$status"
