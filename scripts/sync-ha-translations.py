#!/usr/bin/env python3
"""Synchronize Home Assistant translations from strings.json."""

import shutil
from pathlib import Path


def main() -> None:
    """Copy strings.json to translations/en.json."""
    repo_root = Path(__file__).parent.parent
    strings_file = repo_root / "custom_components" / "tala" / "strings.json"
    translations_file = repo_root / "custom_components" / "tala" / "translations" / "en.json"

    shutil.copy(strings_file, translations_file)

    print(f"Synced {strings_file} to {translations_file}")


if __name__ == "__main__":
    main()
