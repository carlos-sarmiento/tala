from __future__ import annotations

import hashlib
import hmac

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import get_settings
from .database import get_session
from .errors import ApplicationError
from .models import ApiToken


def hash_api_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def bearer_token(authorization: str | None) -> str | None:
    if authorization is None:
        return None
    scheme, separator, token = authorization.partition(" ")
    if separator and scheme.lower() == "bearer" and token:
        return token
    return None


def require_web_access(x_habit_ledger_token: str | None = Header(default=None)) -> None:
    settings = get_settings()
    if settings.disable_auth:
        return
    expected = settings.web_access_token
    if x_habit_ledger_token is None or not hmac.compare_digest(x_habit_ledger_token, expected):
        raise ApplicationError("Browser access token is missing or invalid", "unauthorized", 401)


def require_api_access(
    x_habit_ledger_token: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
    session: Session = Depends(get_session),
) -> None:
    settings = get_settings()
    if settings.disable_auth:
        return
    if x_habit_ledger_token is not None and hmac.compare_digest(
        x_habit_ledger_token, settings.web_access_token
    ):
        return
    token = bearer_token(authorization)
    if token is not None:
        token_hash = hash_api_token(token)
        if session.scalar(select(ApiToken.id).where(ApiToken.token_hash == token_hash)) is not None:
            return
    raise ApplicationError("API token is missing or invalid", "unauthorized", 401)


def require_mcp_access(authorization: str | None = Header(default=None)) -> None:
    settings = get_settings()
    if settings.disable_auth:
        return
    expected = f"Bearer {settings.mcp_bearer_token}"
    if authorization is None or not hmac.compare_digest(authorization, expected):
        raise ApplicationError("MCP bearer token is missing or invalid", "unauthorized", 401)
