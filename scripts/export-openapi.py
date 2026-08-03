from __future__ import annotations

import argparse
import json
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

    # Build the schema against explicit settings so the export never depends on a
    # config.yaml being present on disk.
    from tala_api import config

    config.use_settings(
        config.Settings(
            database_url="sqlite:///:memory:",
            cors_origins=[],
            static_dir=None,
            auth=config.AuthSettings(mcp_bearer_token="openapi-mcp-token-0123456789"),
        )
    )

    from tala_api.main import app

    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(app.openapi(), indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
