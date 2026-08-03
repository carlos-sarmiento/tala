#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Generate into a temporary directory so a check never mutates the tree.
# The temp dir mirrors the package layout (including pyproject.toml) so the
# generator's formatting hooks discover the same ruff configuration.
TEMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TEMP_DIR"' EXIT

mkdir -p "$TEMP_DIR/python-client/src"
cp "$ROOT/packages/python-client/pyproject.toml" "$TEMP_DIR/python-client/pyproject.toml"

export TALA_CLIENT_SCHEMA="$TEMP_DIR/python-client/openapi.json"
export TALA_CLIENT_PACKAGE="$TEMP_DIR/python-client/src/tala_api_client"

"$ROOT/scripts/generate-python-client.sh"

status=0
diff -u "$ROOT/packages/python-client/openapi.json" "$TALA_CLIENT_SCHEMA" || status=1
diff -r -u -x '__pycache__' \
  "$ROOT/packages/python-client/src/tala_api_client" "$TALA_CLIENT_PACKAGE" || status=1

if [[ "$status" -ne 0 ]]; then
  echo "The OpenAPI snapshot or generated Python client is out of date." >&2
  echo "Run: bun run client:generate" >&2
  exit 1
fi

echo "Python client matches the OpenAPI snapshot."
