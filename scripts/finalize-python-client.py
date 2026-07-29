from __future__ import annotations

import argparse
import hashlib
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Finalize generated Tala client artifacts")
    parser.add_argument("--schema", type=Path, required=True)
    parser.add_argument("--package", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    schema = args.schema.resolve()
    package = args.package.resolve()
    digest = hashlib.sha256(schema.read_bytes()).hexdigest()

    (package / "py.typed").touch()
    (package / "contract.py").write_text(
        '"""Metadata for the OpenAPI contract used to generate this client."""\n\n'
        f'OPENAPI_SHA256 = "{digest}"\n',
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
