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

IpNetwork = ipaddress.IPv4Network | ipaddress.IPv6Network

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


# A loopback peer is a process on this machine, which includes a browser on the
# documented direct development listener (no proxy in front). For it the Host is
# the only defence against DNS rebinding, so it must be a loopback name.
_LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def _peer_address(request: Request) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    client = request.client
    if client is None:
        return None
    raw = client.host.strip()
    if raw.startswith("[") and raw.endswith("]"):
        raw = raw[1:-1]
    # A zoned peer is never trusted. It is refused before any unmapping, which
    # would drop the zone and let a scoped peer match a zoneless network.
    if "%" in raw:
        return None
    try:
        return ipaddress.ip_address(raw)
    except ValueError:
        return None


_MAPPED_IPV4 = ipaddress.IPv6Network("::ffff:0:0/96")


def _normalized(
    peer: ipaddress.IPv4Address | ipaddress.IPv6Address,
) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    # A dual-stack listener reports 192.0.2.10 as ::ffff:192.0.2.10. That is
    # the IPv4 peer, so it is matched only as IPv4: an IPv6 rule such as ::/0
    # names IPv6 peers and does not admit it.
    if isinstance(peer, ipaddress.IPv6Address) and peer.ipv4_mapped is not None:
        return peer.ipv4_mapped
    return peer


def _as_ipv4(network: IpNetwork) -> IpNetwork:
    # A configured mapped prefix (inside ::ffff:0:0/96), such as an existing
    # exact ::ffff:192.0.2.10/128 entry, names the IPv4 range it carries. Any
    # other network is compared as written.
    if isinstance(network, ipaddress.IPv6Network) and network.subnet_of(_MAPPED_IPV4):
        mapped = network.network_address.ipv4_mapped
        assert mapped is not None
        return ipaddress.IPv4Network(f"{mapped}/{network.prefixlen - 96}")
    return network


def _host_name(host_header: str) -> str:
    host = host_header.strip().lower()
    if host.startswith("["):
        return host[1 : host.index("]")] if "]" in host else host
    if host.count(":") == 1:
        return host.rsplit(":", 1)[0]
    return host


def is_proxy_authenticated(request: Request) -> bool:
    """True when the request arrives directly from a configured trusted proxy.

    Trust is the socket peer. Tala is reached through an authenticating reverse
    proxy, so the proxy's exact address is the boundary and the request Host is
    not consulted for it: aliases, internal names, ports and case all reach the
    same decision, because the proxy has already routed on Host.

    The one exception is a loopback peer, which is the direct development
    listener (or a local process) with no proxy in front. There a browser under
    an attacker's DNS name also arrives from loopback, so the Host must be a
    loopback name.

    The peer comes straight from the socket. Uvicorn runs with
    --no-proxy-headers, and the app never reads X-Forwarded-For, so a header
    cannot name a trusted peer.
    """
    peer = _peer_address(request)
    if peer is None:
        return False
    peer = _normalized(peer)
    if peer.is_loopback and (_host_name(request.headers.get("host", "")) not in _LOOPBACK_HOSTS):
        return False
    for entry in get_settings().auth.trusted_proxies:
        if any(
            peer.version == network.version and peer in network
            for network in map(_as_ipv4, entry.parsed_networks())
        ):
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
    # compare_digest refuses non-ASCII str (TypeError -> 500); compare bytes so
    # any presented value gets the same constant-time 401.
    if token is None or not hmac.compare_digest(
        token.encode("utf-8", "surrogateescape"),
        get_settings().auth.mcp_bearer_token.encode("utf-8"),
    ):
        raise ApplicationError("MCP bearer token is missing or invalid", "unauthorized", 401)
