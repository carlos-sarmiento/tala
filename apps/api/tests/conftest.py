from __future__ import annotations

import os
import uuid
from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
from alembic.config import Config

from alembic import command

API_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = API_ROOT / "test-tala.db"
DATABASE_URL = os.environ.get("TALA_TEST_DATABASE_URL", f"sqlite:///{DATABASE_PATH}")

MCP_TOKEN = "test-mcp-token-0123456789"
# Trust is the socket peer alone (the request Host is never consulted). The
# trusted proxy is a NON-loopback address, like a reverse proxy at 192.0.2.10 (a
# documentation address), so no test passes merely because the peer is loopback.
TRUSTED_PROXY = "192.0.2.10"
# A direct, non-proxy client on the same network: token auth applies to it.
EXTERNAL_PEER = "192.0.2.20"
# Test-only header that sets the ASGI socket peer for one request. The
# transport consumes it before the app runs, so the app never sees it.
PEER_HEADER = "x-test-peer"
# Kept as the base URL host; any Host works from the proxy.
TRUSTED_HOST = "test"

from tala_api import config  # noqa: E402

config.use_settings(
    config.Settings(
        database_url=DATABASE_URL,
        cors_origins=["http://localhost:5173"],
        static_dir=None,
        auth=config.AuthSettings(
            mcp_bearer_token=MCP_TOKEN,
            trusted_proxies=[config.TrustedProxy(networks=[f"{TRUSTED_PROXY}/32"])],
        ),
    )
)

from tala_api.database import SessionLocal  # noqa: E402
from tala_api.main import app  # noqa: E402
from tala_api.seed import seed_database  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> None:
    if DATABASE_URL.startswith("sqlite"):
        DATABASE_PATH.unlink(missing_ok=True)
    config_file = Config(str(API_ROOT / "alembic.ini"))
    config_file.set_main_option("script_location", str(API_ROOT / "alembic"))
    command.upgrade(config_file, "head")
    # The baseline migration no longer seeds demo data, so load the deterministic
    # fixtures the API tests assert against.
    with SessionLocal() as session:
        seed_database(session)
    yield
    if DATABASE_URL.startswith("sqlite"):
        DATABASE_PATH.unlink(missing_ok=True)
    else:
        command.downgrade(config_file, "base")


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


class PeerTransport(httpx.ASGITransport):
    """ASGITransport whose socket peer defaults to the trusted proxy.

    A request may name another peer with PEER_HEADER; the header is removed
    before the app sees the request.
    """

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        peer = request.headers.pop(PEER_HEADER, TRUSTED_PROXY)
        inner = self.app

        async def with_peer(scope, receive, send):  # type: ignore[no-untyped-def]
            if scope["type"] == "http":
                scope = {**scope, "client": (peer, 40000)}
            await inner(scope, receive, send)

        self.app = with_peer
        try:
            return await super().handle_async_request(request)
        finally:
            self.app = inner


@pytest.fixture
async def client(migrated_database: None) -> AsyncIterator[httpx.AsyncClient]:
    # Requests default to the trusted proxy's peer address (192.0.2.10).
    transport = PeerTransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url=f"http://{TRUSTED_HOST}"
    ) as test_client:
        yield test_client


@pytest.fixture
def trusted_headers() -> dict[str, str]:
    # Requests through the trusted proxy carry no bearer token; the empty header
    # set relies on the default trusted-proxy peer to authenticate.
    return {}


@pytest.fixture
def external_headers() -> dict[str, str]:
    # Marks a request as a direct, non-proxy client so bearer-token auth applies.
    return {PEER_HEADER: EXTERNAL_PEER}


@pytest.fixture
def mcp_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {MCP_TOKEN}"}


@pytest.fixture
async def home_assistant_headers(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> dict[str, str]:
    response = await client.post(
        "/api/access-tokens",
        headers=trusted_headers,
        json={"name": f"Home Assistant {uuid.uuid4()}"},
    )
    assert response.status_code == 201
    # Present the managed token from a non-proxy client so the token itself does
    # the authenticating (a proxy request would be authorized regardless).
    return {"Authorization": f"Bearer {response.json()['token']}", PEER_HEADER: EXTERNAL_PEER}
