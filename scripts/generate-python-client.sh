#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCHEMA="${TALA_CLIENT_SCHEMA:-$ROOT/packages/python-client/openapi.json}"
PACKAGE="${TALA_CLIENT_PACKAGE:-$ROOT/packages/python-client/src/tala_api_client}"

mkdir -p "$(dirname "$PACKAGE")"
uv --directory "$ROOT/apps/api" run python "$ROOT/scripts/export-openapi.py" --output "$SCHEMA"
uvx --from openapi-python-client==0.29.0 openapi-python-client generate \
  --path "$SCHEMA" \
  --meta none \
  --output-path "$PACKAGE" \
  --overwrite \
  --fail-on-warning
uv --directory "$ROOT/apps/api" run python "$ROOT/scripts/finalize-python-client.py" \
  --schema "$SCHEMA" \
  --package "$PACKAGE"
(cd "$PACKAGE" && uvx --from ruff==0.16.0 ruff clean)
