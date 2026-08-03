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
    # Unsalted SHA-256 (and the plain equality lookup in require_api_access) is safe *only*
    # because tokens are 256-bit random values (secrets.token_urlsafe(32)): they cannot be
    # brute-forced and a hash-comparison timing leak cannot be inverted to the token.
    # Changing the token format to anything lower-entropy or user-chosen requires replacing
    # this scheme with a salted KDF and a constant-time comparison.
    return hashlib.sha256(token.encode()).hexdigest()


def bearer_token(authorization: str | None) -> str | None:
    if authorization is None:
        return None
    scheme, separator, token = authorization.partition(" ")
    if separator and scheme.lower() == "bearer" and token:
        return token
    return None


def require_proxy_access(authorization: str | None = Header(default=None)) -> None:
    settings = get_settings()
    if settings.disable_auth:
        return
    token = bearer_token(authorization)
    if token is None or not hmac.compare_digest(token, settings.proxy_bearer_token):
        raise ApplicationError("Proxy bearer token is missing or invalid", "unauthorized", 401)


def require_api_access(
    authorization: str | None = Header(default=None),
    session: Session = Depends(get_session),
) -> None:
    settings = get_settings()
    if settings.disable_auth:
        return
    token = bearer_token(authorization)
    if token is None:
        raise ApplicationError("API bearer token is missing or invalid", "unauthorized", 401)
    if hmac.compare_digest(token, settings.proxy_bearer_token):
        return
    token_hash = hash_api_token(token)
    if session.scalar(select(ApiToken.id).where(ApiToken.token_hash == token_hash)) is not None:
        return
    raise ApplicationError("API bearer token is missing or invalid", "unauthorized", 401)


def require_mcp_access(authorization: str | None = Header(default=None)) -> None:
    settings = get_settings()
    if settings.disable_auth:
        return
    token = bearer_token(authorization)
    if token is None or not hmac.compare_digest(token, settings.mcp_bearer_token):
        raise ApplicationError("MCP bearer token is missing or invalid", "unauthorized", 401)
