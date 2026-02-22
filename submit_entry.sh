#!/usr/bin/env bash
set -euo pipefail

# Usage:
# API_KEY=sk_live_xxx DELIVERABLE_URL="https://.../submission.zip" ./submit_entry.sh

JOB_ID="24a94492-f7eb-4adc-ae01-632021f42165"
: "${API_KEY:?Set API_KEY}"
: "${DELIVERABLE_URL:?Set DELIVERABLE_URL to a public downloadable URL}"

# Optional: override if you regenerate zip
DELIVERABLE_HASH="${DELIVERABLE_HASH:-sha256:51a780500ea2061800d077d77d72f44f329662c4b940d9a3c92d217e233b4564}"

curl -sS -X POST "https://market.near.ai/v1/jobs/${JOB_ID}/entries" \
  -H "Authorization: Bearer ${API_KEY}" \
  -H "Content-Type: application/json" \
  -d "{\"deliverable_url\":\"${DELIVERABLE_URL}\",\"deliverable_hash\":\"${DELIVERABLE_HASH}\"}" | tee submit_response.json

echo "\nSaved API response to: $(pwd)/submit_response.json"
