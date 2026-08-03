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
DATABASE_PATH = API_ROOT / "test-habit-ledger.db"
DATABASE_URL = os.environ.get("HABIT_LEDGER_TEST_DATABASE_URL", f"sqlite:///{DATABASE_PATH}")

os.environ["HABIT_LEDGER_DATABASE_URL"] = DATABASE_URL
os.environ["HABIT_LEDGER_WEB_ACCESS_TOKEN"] = "test-web-token-0123456789"
os.environ["HABIT_LEDGER_MCP_BEARER_TOKEN"] = "test-mcp-token-0123456789"
os.environ["HABIT_LEDGER_CORS_ORIGINS"] = '["http://localhost:5173"]'
os.environ["HABIT_LEDGER_PROFILE_TIMEZONE"] = "America/Chicago"

from habit_ledger_api.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> None:
    if DATABASE_URL.startswith("sqlite"):
        DATABASE_PATH.unlink(missing_ok=True)
    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(API_ROOT / "alembic"))
    command.upgrade(config, "head")
    yield
    if DATABASE_URL.startswith("sqlite"):
        DATABASE_PATH.unlink(missing_ok=True)
    else:
        command.downgrade(config, "base")


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def client(migrated_database: None) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client


@pytest.fixture
def web_headers() -> dict[str, str]:
    return {"X-Habit-Ledger-Token": "test-web-token-0123456789"}


@pytest.fixture
def mcp_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {os.environ['HABIT_LEDGER_MCP_BEARER_TOKEN']}"}


@pytest.fixture
async def home_assistant_headers(
    client: httpx.AsyncClient, web_headers: dict[str, str]
) -> dict[str, str]:
    response = await client.post(
        "/api/access-tokens",
        headers=web_headers,
        json={"name": f"Home Assistant {uuid.uuid4()}"},
    )
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['token']}"}
