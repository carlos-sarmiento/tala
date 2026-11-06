"""The public OpenAPI document at ``/.well-known/openapi.json``."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from tala_api.main import OPENAPI_PATH, app

pytestmark = pytest.mark.anyio

SNAPSHOT = Path(__file__).resolve().parents[3] / "packages" / "python-client" / "openapi.json"


async def test_get_serves_the_document_without_credentials(
    client: httpx.AsyncClient, external_headers: dict[str, str]
) -> None:
    response = await client.get(OPENAPI_PATH, headers=external_headers, follow_redirects=False)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.headers["cache-control"] == "public, max-age=300"
    document = response.json()
    assert document["openapi"].startswith("3.")
    assert document == app.openapi()
    assert OPENAPI_PATH not in document["paths"]


async def test_served_document_matches_the_client_snapshot(
    client: httpx.AsyncClient,
) -> None:
    served = (await client.get(OPENAPI_PATH)).json()
    assert served == json.loads(SNAPSHOT.read_text(encoding="utf-8"))


async def test_head_is_public(
    client: httpx.AsyncClient, external_headers: dict[str, str]
) -> None:
    response = await client.head(OPENAPI_PATH, headers=external_headers)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.content == b""


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
async def test_other_methods_are_rejected(
    client: httpx.AsyncClient, external_headers: dict[str, str], method: str
) -> None:
    response = await client.request(method, OPENAPI_PATH, headers=external_headers)
    assert response.status_code == 405


@pytest.mark.parametrize(
    "path",
    [
        "/api/docs",
        "/api/redoc",
        "/api/openapi.json",
        "/docs",
        "/redoc",
        "/openapi.json",
        "/.well-known/openapi.json/",
        "/.well-known/openapi.jsonx",
        "/.well-known/openapi",
        "/api/.well-known/openapi.json",
    ],
)
async def test_old_docs_and_nearby_paths_do_not_serve_the_document(
    client: httpx.AsyncClient, external_headers: dict[str, str], path: str
) -> None:
    response = await client.get(path, headers=external_headers, follow_redirects=False)
    assert response.status_code != 200
    assert '"openapi"' not in response.text
    assert "swagger" not in response.text.lower()


async def test_api_routes_still_require_authentication(
    client: httpx.AsyncClient, external_headers: dict[str, str]
) -> None:
    assert (await client.get("/api/context", headers=external_headers)).status_code == 401


async def test_document_contains_no_secrets(
    client: httpx.AsyncClient, mcp_headers: dict[str, str]
) -> None:
    body = (await client.get(OPENAPI_PATH)).text
    assert mcp_headers["Authorization"].removeprefix("Bearer ") not in body
    assert "tala.example.com" not in body
