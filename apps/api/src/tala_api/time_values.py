from __future__ import annotations

import re
from datetime import time

TIME_PATTERN = re.compile(r"^(?P<hour>\d{1,2})(?::?(?P<minute>\d{2}))?\s*(?P<ampm>am|pm)?$", re.I)


class TimeParseError(ValueError):
    pass


def parse_time_input(value: str) -> time:
    normalized = value.strip().lower().replace(".", "")
    match = TIME_PATTERN.fullmatch(normalized)
    if match is None:
        raise TimeParseError("Enter a time like 7, 730, 07:30, 7:30am, or 7 am")

    hour = int(match.group("hour"))
    minute_text = match.group("minute")
    minute = int(minute_text) if minute_text is not None else 0
    ampm = match.group("ampm")

    if minute > 59:
        raise TimeParseError("Minutes must be between 00 and 59")
    if ampm:
        if not 1 <= hour <= 12:
            raise TimeParseError("12-hour times must use an hour from 1 to 12")
        hour = hour % 12 + (12 if ampm == "pm" else 0)
    elif not 0 <= hour <= 23:
        raise TimeParseError("24-hour times must use an hour from 0 to 23")

    return time(hour=hour, minute=minute)


def serialize_time(value: time | None) -> str | None:
    return value.strftime("%H:%M") if value is not None else None
