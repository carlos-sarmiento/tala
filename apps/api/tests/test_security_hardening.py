from __future__ import annotations

from pathlib import Path

import httpx
import pytest
import yaml
from pydantic import ValidationError

from tala_api import config

REPO_ROOT = Path(__file__).resolve().parents[3]

pytestmark = pytest.mark.anyio


def _example_tokens() -> list[str]:
    tokens = []
    for path in ("config.example.yaml", "deploy/config.production.example.yaml"):
        document = yaml.safe_load((REPO_ROOT / path).read_text())
        tokens.append(document["auth"]["mcp_bearer_token"])
    return tokens


@pytest.mark.parametrize("token", _example_tokens())
def test_shipped_example_tokens_are_refused(token: str) -> None:
    with pytest.raises(ValidationError) as excinfo:
        config.AuthSettings(mcp_bearer_token=token)
    assert "placeholder" in str(excinfo.value)
    assert token not in str(excinfo.value)


@pytest.mark.parametrize(
    "token",
    [
        "CHANGEME-CHANGEME-1234",
        "my-placeholder-token-value",
        "aaaaaaaaaaaaaaaaaaaaaaaa",
        "abababababababababababab",
        "0000111100001111",
    ],
)
def test_placeholder_and_low_entropy_tokens_are_refused(token: str) -> None:
    with pytest.raises(ValidationError) as excinfo:
        config.AuthSettings(mcp_bearer_token=token)
    assert token not in str(excinfo.value)


def test_random_token_is_accepted() -> None:
    import secrets

    token = secrets.token_urlsafe(32)
    assert config.AuthSettings(mcp_bearer_token=token).mcp_bearer_token == token


async def test_non_ascii_bearer_is_401_not_500(client: httpx.AsyncClient) -> None:
    response = await client.get(
        "/mcp", headers=[(b"authorization", "Bearer tökén-ünïcode-value".encode())]
    )
    assert response.status_code == 401


@pytest.mark.parametrize("path", ["/health", "/api/habits", "/mcp"])
async def test_security_headers_on_every_response(client: httpx.AsyncClient, path: str) -> None:
    response = await client.get(path)
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert response.headers["strict-transport-security"].startswith("max-age=")
