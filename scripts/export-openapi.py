from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export Tala's canonical OpenAPI contract")
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    repository_root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(repository_root / "apps" / "api" / "src"))

    os.environ.setdefault("TALA_DATABASE_URL", "sqlite:///:memory:")
    os.environ.setdefault("TALA_PROXY_BEARER_TOKEN", "openapi-proxy-token-0123456789")
    os.environ.setdefault("TALA_MCP_BEARER_TOKEN", "openapi-mcp-token-0123456789")
    os.environ.setdefault("TALA_CORS_ORIGINS", "[]")
    os.environ.setdefault("TALA_PROFILE_TIMEZONE", "UTC")

    from tala_api.main import app

    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(app.openapi(), indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
