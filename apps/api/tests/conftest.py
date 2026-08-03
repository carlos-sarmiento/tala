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
# Requests reaching the app with this Host are treated as arriving through the
# trusted proxy (paired with the loopback peer address httpx.ASGITransport uses).
TRUSTED_HOST = "test"
# Any other Host makes the same peer look like a direct, non-proxy client, so
# token-based auth is exercised for real.
EXTERNAL_HOST = "external.invalid"

from tala_api import config  # noqa: E402

config.use_settings(
    config.Settings(
        database_url=DATABASE_URL,
        cors_origins=["http://localhost:5173"],
        static_dir=None,
        auth=config.AuthSettings(
            mcp_bearer_token=MCP_TOKEN,
            trusted_proxies=[
                config.TrustedProxy(
                    networks=["127.0.0.1/32", "::1/128"],
                    hosts=[TRUSTED_HOST, "testserver", "localhost"],
                )
            ],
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


@pytest.fixture
async def client(migrated_database: None) -> AsyncIterator[httpx.AsyncClient]:
    # base_url host is TRUSTED_HOST, so requests default to trusted-proxy auth;
    # httpx.ASGITransport reports the peer address as 127.0.0.1.
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url=f"http://{TRUSTED_HOST}"
    ) as test_client:
        yield test_client


@pytest.fixture
def trusted_headers() -> dict[str, str]:
    # Requests through the trusted proxy carry no bearer token; the empty header
    # set relies on the default TRUSTED_HOST + loopback peer to authenticate.
    return {}


@pytest.fixture
def external_headers() -> dict[str, str]:
    # Marks a request as a direct, non-proxy client so bearer-token auth applies.
    return {"host": EXTERNAL_HOST}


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
    return {"Authorization": f"Bearer {response.json()['token']}", "host": EXTERNAL_HOST}
