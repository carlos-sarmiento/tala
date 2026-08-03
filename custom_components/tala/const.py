from __future__ import annotations

from typing import Final

DOMAIN: Final = "tala"

CONF_TOKEN: Final = "token"
CONF_STATS_DAYS: Final = "stats_days"
CONF_URL: Final = "url"

DEFAULT_STATS_DAYS: Final = 30
DEFAULT_SCAN_INTERVAL_SECONDS: Final = 60

ATTR_HABIT: Final = "habit"
ATTR_DATE: Final = "date"
ATTR_NOTE: Final = "note"
ATTR_VALUE: Final = "value"
ATTR_SELECTIONS: Final = "selections"

SERVICE_MARK_DONE: Final = "mark_done"
SERVICE_SET_NUMERIC: Final = "set_numeric"
SERVICE_SET_TIME: Final = "set_time"
SERVICE_SET_SELECTION: Final = "set_selection"
SERVICE_SKIP: Final = "skip"
SERVICE_CLEAR: Final = "clear"

SERVICE_NAMES: Final = (
    SERVICE_MARK_DONE,
    SERVICE_SET_NUMERIC,
    SERVICE_SET_TIME,
    SERVICE_SET_SELECTION,
    SERVICE_SKIP,
    SERVICE_CLEAR,
)
