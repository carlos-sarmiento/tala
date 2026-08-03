from __future__ import annotations

import hashlib
import hmac
import ipaddress
from datetime import UTC, datetime, timedelta

from fastapi import Depends, Request, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import get_settings
from .database import get_session
from .errors import ApplicationError
from .models import ApiToken

# Modeling bearer auth as an HTTPBearer security scheme (rather than a raw
# Authorization header parameter) gives the OpenAPI document a real
# components.securitySchemes entry and per-operation security requirements.
# auto_error=False lets trusted-proxy requests through with no credentials.
bearer_scheme = HTTPBearer(auto_error=False)


def hash_api_token(token: str) -> str:
    # Unsalted SHA-256 (and the plain equality lookup in require_api_access) is safe *only*
    # because tokens are 256-bit random values (secrets.token_urlsafe(32)): they cannot be
    # brute-forced and a hash-comparison timing leak cannot be inverted to the token.
    # Changing the token format to anything lower-entropy or user-chosen requires replacing
    # this scheme with a salted KDF and a constant-time comparison.
    return hashlib.sha256(token.encode()).hexdigest()


def _host_without_port(host_header: str) -> str:
    host = host_header.strip()
    if host.startswith("["):  # bracketed IPv6 literal, e.g. [::1]:8000
        return host[1 : host.index("]")] if "]" in host else host
    if host.count(":") == 1:  # host:port
        return host.rsplit(":", 1)[0]
    return host  # bare hostname or bracket-less IPv6 (no port)


def is_proxy_authenticated(request: Request) -> bool:
    """True when the request arrives through a configured trusted access proxy.

    Both conditions must hold for the same trusted-proxy entry: the direct socket
    peer address falls inside one of its networks, and the request Host matches
    one of its hosts. The peer address comes straight from the socket — the app
    deliberately does not honor X-Forwarded-For, so this signal cannot be spoofed
    by an upstream header.
    """
    client = request.client
    if client is None:
        return False
    try:
        peer = ipaddress.ip_address(client.host)
    except ValueError:
        return False
    host = _host_without_port(request.headers.get("host", ""))
    for entry in get_settings().auth.trusted_proxies:
        if host in entry.hosts and any(peer in network for network in entry.parsed_networks()):
            return True
    return False


def _bearer(credentials: HTTPAuthorizationCredentials | None) -> str | None:
    if credentials is None:
        return None
    if credentials.scheme.lower() != "bearer" or not credentials.credentials:
        return None
    return credentials.credentials


def require_api_access(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Security(bearer_scheme),
    session: Session = Depends(get_session),
) -> None:
    # A request is authorized if it carries a valid managed token, or if it
    # carries no credential and comes through the trusted proxy (the access
    # proxy already authenticated the human). A presented credential is always
    # validated on its own merits and never falls back to proxy trust —
    # otherwise a proxy route that forwards token-carrying requests without
    # interactive auth would accept any garbage bearer value.
    token = _bearer(credentials)
    if token is not None:
        api_token = session.scalar(
            select(ApiToken).where(ApiToken.token_hash == hash_api_token(token))
        )
        if api_token is not None:
            _record_token_use(session, api_token)
            return
        raise ApplicationError("API bearer token is missing or invalid", "unauthorized", 401)
    if is_proxy_authenticated(request):
        return
    raise ApplicationError("API bearer token is missing or invalid", "unauthorized", 401)


def require_token_management(request: Request) -> None:
    # Managing API tokens is reserved for the web UI reaching Tala through the
    # trusted proxy. Managed tokens cannot mint or revoke other tokens, and direct
    # callers without proxy trust are refused.
    if is_proxy_authenticated(request):
        return
    raise ApplicationError(
        "API token management is only available through the trusted proxy", "unauthorized", 401
    )


def _record_token_use(session: Session, api_token: ApiToken) -> None:
    # Track last use for the token management UI. Throttle the write to at most once per
    # minute so a busy client does not incur a DB write on every authenticated request.
    # last_used_at round-trips as a naive UTC value on SQLite, so normalize before comparing.
    now = datetime.now(UTC)
    last_used = api_token.last_used_at
    if last_used is not None and last_used.tzinfo is None:
        last_used = last_used.replace(tzinfo=UTC)
    if last_used is None or now - last_used >= timedelta(seconds=60):
        api_token.last_used_at = now
        session.commit()


def require_mcp_access(
    credentials: HTTPAuthorizationCredentials | None = Security(bearer_scheme),
) -> None:
    # MCP keeps its own dedicated bearer token; trusted-proxy requests do not
    # bypass it.
    token = _bearer(credentials)
    if token is None or not hmac.compare_digest(token, get_settings().auth.mcp_bearer_token):
        raise ApplicationError("MCP bearer token is missing or invalid", "unauthorized", 401)
