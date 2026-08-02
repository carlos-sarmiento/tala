from __future__ import annotations

import hmac

from fastapi import Header

from .config import get_settings
from .errors import ApplicationError


def require_web_access(x_habit_ledger_token: str | None = Header(default=None)) -> None:
    settings = get_settings()
    if settings.disable_auth:
        return
    expected = settings.web_access_token
    if x_habit_ledger_token is None or not hmac.compare_digest(x_habit_ledger_token, expected):
        raise ApplicationError("Browser access token is missing or invalid", "unauthorized", 401)


def require_mcp_access(authorization: str | None = Header(default=None)) -> None:
    settings = get_settings()
    if settings.disable_auth:
        return
    expected = f"Bearer {settings.mcp_bearer_token}"
    if authorization is None or not hmac.compare_digest(authorization, expected):
        raise ApplicationError("MCP bearer token is missing or invalid", "unauthorized", 401)


def require_home_assistant_access(authorization: str | None = Header(default=None)) -> None:
    settings = get_settings()
    if settings.disable_auth:
        return
    expected = f"Bearer {settings.home_assistant_bearer_token}"
    if authorization is None or not hmac.compare_digest(authorization, expected):
        raise ApplicationError(
            "Home Assistant bearer token is missing or invalid", "unauthorized", 401
        )
