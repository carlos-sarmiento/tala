#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

"$ROOT/scripts/generate-python-client.sh"

if [[ -n "$(git -C "$ROOT" status --porcelain -- \
  packages/python-client/openapi.json \
  packages/python-client/src/tala_api_client)" ]]; then
  echo "The OpenAPI snapshot or generated Python client is out of date:" >&2
  git -C "$ROOT" status --short -- \
    packages/python-client/openapi.json \
    packages/python-client/src/tala_api_client >&2
  git -C "$ROOT" diff -- \
    packages/python-client/openapi.json \
    packages/python-client/src/tala_api_client >&2
  exit 1
fi
