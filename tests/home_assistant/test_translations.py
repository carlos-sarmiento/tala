from __future__ import annotations

import json
from pathlib import Path


def test_en_json_matches_strings_json() -> None:
    """Verify translations/en.json is mechanically derived from strings.json."""
    tala_dir = Path(__file__).parent.parent.parent / "custom_components" / "tala"
    strings_file = tala_dir / "strings.json"
    translations_file = tala_dir / "translations" / "en.json"

    with open(strings_file) as f:
        strings = json.load(f)

    with open(translations_file) as f:
        translations = json.load(f)

    assert strings == translations, (
        "translations/en.json must be identical to strings.json. "
        "Run scripts/sync-ha-translations.py to regenerate."
    )
