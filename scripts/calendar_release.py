from __future__ import annotations

import argparse
import json
import re
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

CALENDAR_TAG = re.compile(r"^v(\d{4})\.(\d{2})\.(\d{2})(?:-(\d+))?$")


@dataclass(frozen=True)
class ReleaseVersion:
    release_tag: str
    package_version: str
    date_version: str
    sequence: int


def parse_calendar_tag(tag: str) -> tuple[date, int] | None:
    match = CALENDAR_TAG.fullmatch(tag.strip())
    if not match:
        return None
    try:
        release_date = date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None
    return release_date, int(match.group(4) or 0)


def version_from_tag(tag: str) -> ReleaseVersion:
    parsed = parse_calendar_tag(tag)
    if parsed is None:
        raise ValueError(f"Invalid Tala calendar release tag: {tag}")
    release_date, sequence = parsed
    date_version = release_date.strftime("%Y.%m.%d")
    package_version = date_version if sequence == 0 else f"{date_version}.post{sequence}"
    return ReleaseVersion(
        release_tag=tag,
        package_version=package_version,
        date_version=date_version,
        sequence=sequence,
    )


def select_release_version(
    release_date: date,
    existing_tags: Iterable[str],
    head_tags: Iterable[str] = (),
) -> ReleaseVersion:
    reusable = [
        (parsed, tag.strip())
        for tag in head_tags
        if (parsed := parse_calendar_tag(tag)) is not None
    ]
    if reusable:
        _, release_tag = max(reusable, key=lambda item: item[0])
        return version_from_tag(release_tag)

    date_version = release_date.strftime("%Y.%m.%d")
    base_tag = f"v{date_version}"
    sequences = [
        parsed[1]
        for tag in existing_tags
        if (parsed := parse_calendar_tag(tag)) is not None and parsed[0] == release_date
    ]
    sequence = max(sequences) + 1 if sequences else 0
    release_tag = base_tag if sequence == 0 else f"{base_tag}-{sequence}"
    return version_from_tag(release_tag)


def read_tags(path: Path | None) -> list[str]:
    if path is None:
        return []
    return path.read_text(encoding="utf-8").splitlines()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Select Tala's shared calendar release version")
    parser.add_argument("--date", required=True, help="Release date in YYYY-MM-DD format")
    parser.add_argument("--tags-file", type=Path, help="Newline-delimited existing Git tags")
    parser.add_argument(
        "--head-tags-file",
        type=Path,
        help="Newline-delimited Git tags already pointing at the release commit",
    )
    parser.add_argument("--github-output", type=Path, help="Append values to a GitHub output file")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    release_date = date.fromisoformat(args.date)
    version = select_release_version(
        release_date,
        read_tags(args.tags_file),
        read_tags(args.head_tags_file),
    )
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as output:
            for key, value in asdict(version).items():
                output.write(f"{key}={value}\n")
    print(json.dumps(asdict(version), sort_keys=True))


if __name__ == "__main__":
    main()
