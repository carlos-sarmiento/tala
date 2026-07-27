from __future__ import annotations

from datetime import time

import pytest

from habit_ledger_api.time_values import TimeParseError, parse_time_input


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("7", time(7, 0)),
        ("730", time(7, 30)),
        ("07:30", time(7, 30)),
        ("7:30am", time(7, 30)),
        ("7 am", time(7, 0)),
        ("12 am", time(0, 0)),
        ("12 pm", time(12, 0)),
    ],
)
def test_time_parser_accepts_flexible_input(raw: str, expected: time) -> None:
    assert parse_time_input(raw) == expected


@pytest.mark.parametrize("raw", ["24:00", "7:99", "noon", "13pm"])
def test_time_parser_rejects_invalid_input(raw: str) -> None:
    with pytest.raises(TimeParseError):
        parse_time_input(raw)
