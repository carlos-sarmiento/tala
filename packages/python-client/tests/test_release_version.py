from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPOSITORY_ROOT))

from scripts.calendar_release import select_release_version  # noqa: E402


def test_first_release_of_day_has_no_sequence() -> None:
    version = select_release_version(date(2026, 7, 12), ["v2026.07.11", "not-a-release"])

    assert version.release_tag == "v2026.07.12"
    assert version.package_version == "2026.07.12"
    assert version.sequence == 0


def test_later_releases_increment_the_highest_sequence() -> None:
    version = select_release_version(
        date(2026, 7, 12),
        ["v2026.07.12", "v2026.07.12-1", "v2026.07.12-3", "v2026.07.13"],
    )

    assert version.release_tag == "v2026.07.12-4"
    assert version.package_version == "2026.07.12.post4"
    assert version.sequence == 4


def test_existing_suffix_without_base_still_increments() -> None:
    version = select_release_version(date(2026, 7, 12), ["v2026.07.12-1"])

    assert version.release_tag == "v2026.07.12-2"
    assert version.package_version == "2026.07.12.post2"


def test_rerun_reuses_calendar_tag_already_pointing_at_commit() -> None:
    version = select_release_version(
        date(2026, 7, 13),
        ["v2026.07.12", "v2026.07.12-1"],
        ["other-tag", "v2026.07.12-1"],
    )

    assert version.release_tag == "v2026.07.12-1"
    assert version.package_version == "2026.07.12.post1"


def test_invalid_calendar_tags_are_ignored() -> None:
    version = select_release_version(
        date(2026, 7, 12),
        ["v2026.7.12", "v2026.02.30", "v2026.07.12-preview"],
    )

    assert version.release_tag == "v2026.07.12"
