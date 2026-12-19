"""Trusted-proxy auth is the socket peer alone; the request Host never matters.

Tala is reached only through an authenticating reverse proxy. The test proxy is
a non-loopback documentation address (192.0.2.10) so nothing passes merely
because the peer is loopback.
"""

from __future__ import annotations

import asyncio
import json
import logging
import shlex
import socket
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
import uvicorn
from conftest import EXTERNAL_PEER, MCP_TOKEN, PEER_HEADER
from pydantic import ValidationError

from tala_api import config

REPO_ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def trust(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Restore the suite's settings after a test installs its own."""
    previous = config.get_settings()
    yield
    config.use_settings(previous)


def _trusting(*networks: str) -> config.Settings:
    base = config.get_settings()
    return base.model_copy(
        update={
            "auth": base.auth.model_copy(
                update={"trusted_proxies": [config.TrustedProxy(networks=list(networks))]}
            )
        }
    )


pytestmark = pytest.mark.anyio


@pytest.mark.parametrize(
    "host",
    [
        "tala.example.com",
        "tala.test:8000",
        "TALA.EXAMPLE.COM",
        "[::1]:8000",
        "unrelated.example",
    ],
)
async def test_any_host_from_the_proxy_is_trusted(client: httpx.AsyncClient, host: str) -> None:
    # Aliases, internal names, ports and case all reach the same trust decision.
    response = await client.get("/api/context", headers={"host": host})
    assert response.status_code == 200


async def test_production_host_from_a_direct_peer_is_not_trusted(
    client: httpx.AsyncClient,
) -> None:
    # The right Host from the wrong peer earns nothing.
    response = await client.get(
        "/api/context", headers={"host": "tala.example.com", PEER_HEADER: EXTERNAL_PEER}
    )
    assert response.status_code == 401


async def test_forwarded_headers_from_a_direct_peer_are_ignored(
    client: httpx.AsyncClient,
) -> None:
    response = await client.get(
        "/api/context",
        headers={
            PEER_HEADER: EXTERNAL_PEER,
            "x-forwarded-for": "192.0.2.10",
            "x-real-ip": "192.0.2.10",
            "forwarded": "for=192.0.2.10",
        },
    )
    assert response.status_code == 401


async def test_ipv4_mapped_proxy_peer_is_trusted(client: httpx.AsyncClient) -> None:
    # A dual-stack listener reports the proxy as ::ffff:192.0.2.10.
    response = await client.get("/api/context", headers={PEER_HEADER: "::ffff:192.0.2.10"})
    assert response.status_code == 200


async def test_zoned_peer_is_not_trusted(client: httpx.AsyncClient) -> None:
    # Unmapping would drop the zone and match 192.0.2.10; it is refused first.
    response = await client.get("/api/context", headers={PEER_HEADER: "::ffff:192.0.2.10%eth0"})
    assert response.status_code == 401


async def test_token_management_follows_the_peer_not_the_host(
    client: httpx.AsyncClient,
) -> None:
    alias = await client.get("/api/access-tokens", headers={"host": "tala.test"})
    assert alias.status_code == 200
    direct = await client.get(
        "/api/access-tokens", headers={"host": "tala.example.com", PEER_HEADER: EXTERNAL_PEER}
    )
    assert direct.status_code == 401


def test_legacy_hosts_key_still_loads_and_is_ignored(caplog: pytest.LogCaptureFixture) -> None:
    # The deployed config still names hosts; it must keep loading unchanged.
    # Alembic's fileConfig disables existing loggers, so re-enable this one.
    logger = logging.getLogger("tala.config")
    previous_disabled = logger.disabled
    logger.disabled = False
    try:
        with caplog.at_level(logging.WARNING, logger="tala.config"):
            proxy = config.TrustedProxy(networks=["192.0.2.10/32"], hosts=["tala.example.com"])
    finally:
        logger.disabled = previous_disabled
    assert [str(n) for n in proxy.parsed_networks()] == ["192.0.2.10/32"]
    assert "hosts is ignored" in caplog.text
    assert "tala.example.com" not in caplog.text


def test_hosts_key_is_optional() -> None:
    assert config.TrustedProxy(networks=["192.0.2.10/32"]).hosts is None


@pytest.mark.parametrize(
    ("network", "message"),
    [
        ("fe80::1%eth0/128", "networks[0] must not carry a zone ID"),
        ("not-a-network-sentinel", "networks[0] is not an IP network"),
    ],
)
def test_bad_networks_fail_at_startup_without_echo(network: str, message: str) -> None:
    with pytest.raises(ValidationError) as excinfo:
        config.Settings(
            database_url="sqlite://",
            cors_origins=[],
            auth={
                "mcp_bearer_token": MCP_TOKEN,
                "trusted_proxies": [{"networks": [network]}],
            },
        )
    text = str(excinfo.value)
    assert message in text
    assert network not in text
    assert "sentinel" not in text and "eth0" not in text


@pytest.mark.parametrize(
    ("network", "peer"),
    [
        ("::ffff:192.0.2.10/128", "::ffff:192.0.2.10"),
        ("::ffff:192.0.2.10/128", "192.0.2.10"),
        ("192.0.2.10/32", "::ffff:192.0.2.10"),
        ("192.0.2.10/32", "192.0.2.10"),
    ],
)
async def test_mapped_and_plain_entries_match_either_peer_spelling(
    client: httpx.AsyncClient, trust: None, network: str, peer: str
) -> None:
    # An existing exact mapped /128 entry keeps matching its proxy.
    config.use_settings(_trusting(network))
    response = await client.get("/api/access-tokens", headers={PEER_HEADER: peer})
    assert response.status_code == 200


async def test_mapped_entry_does_not_admit_a_neighbour(
    client: httpx.AsyncClient, trust: None
) -> None:
    config.use_settings(_trusting("::ffff:192.0.2.10/128"))
    for peer in ("192.0.2.20", "::ffff:192.0.2.20"):
        response = await client.get("/api/access-tokens", headers={PEER_HEADER: peer})
        assert response.status_code == 401, peer


@pytest.mark.parametrize("network", ["::/0", "64:ff9b::/96", "2001:db8::/32", "::ffff:0:0/95"])
@pytest.mark.parametrize(
    "peer", ["192.0.2.10", "::ffff:192.0.2.10", "203.0.113.7", "::ffff:203.0.113.7"]
)
async def test_ipv4_peer_stays_outside_an_ipv6_only_rule(
    client: httpx.AsyncClient, trust: None, network: str, peer: str
) -> None:
    # In either spelling, an IPv4 peer is matched as IPv4. Only a configured
    # mapped prefix (inside ::ffff:0:0/96) names IPv4 peers; a wider IPv6 rule
    # that merely contains the mapped range does not.
    config.use_settings(_trusting(network))
    response = await client.get("/api/access-tokens", headers={PEER_HEADER: peer})
    assert response.status_code == 401


async def test_mapped_prefix_names_its_ipv4_range(client: httpx.AsyncClient, trust: None) -> None:
    config.use_settings(_trusting("::ffff:192.0.2.0/120"))
    for peer, status in (
        ("192.0.2.20", 200),
        ("::ffff:192.0.2.20", 200),
        ("198.51.100.10", 401),
        ("::ffff:198.51.100.10", 401),
    ):
        response = await client.get("/api/access-tokens", headers={PEER_HEADER: peer})
        assert response.status_code == status, peer


@pytest.mark.parametrize("host", ["localhost", "localhost:8000", "127.0.0.1:8000", "[::1]:8000"])
@pytest.mark.parametrize("peer", ["127.0.0.1", "::1", "::ffff:127.0.0.1"])
async def test_direct_dev_listener_trusts_loopback_names(
    client: httpx.AsyncClient, trust: None, host: str, peer: str
) -> None:
    # The documented local setup trusts loopback with no proxy in front.
    config.use_settings(_trusting("127.0.0.1/32", "::1/128"))
    response = await client.get("/api/access-tokens", headers={PEER_HEADER: peer, "host": host})
    assert response.status_code == 200


@pytest.mark.parametrize("host", ["attacker.example", "tala.example.com", "127.0.0.1.nip.io:8000"])
async def test_direct_dev_listener_refuses_other_hosts(
    client: httpx.AsyncClient, trust: None, host: str
) -> None:
    # DNS rebinding: a page under another name reaches the dev listener from
    # loopback. It must not become the token administrator.
    config.use_settings(_trusting("127.0.0.1/32", "::1/128"))
    response = await client.get(
        "/api/access-tokens", headers={PEER_HEADER: "127.0.0.1", "host": host}
    )
    assert response.status_code == 401


def test_every_launch_path_disables_uvicorn_proxy_headers() -> None:
    dockerfile = (REPO_ROOT / "deploy" / "Dockerfile").read_text()
    cmd = next(line for line in dockerfile.splitlines() if line.startswith("CMD "))
    assert "uvicorn" in cmd and "--no-proxy-headers" in shlex.split(json.loads(cmd[4:])[-1])
    scripts = json.loads((REPO_ROOT / "package.json").read_text())["scripts"]
    launches = [s for s in scripts.values() if "uvicorn" in s]
    assert launches and all("--no-proxy-headers" in shlex.split(s) for s in launches)
    # The Playwright API server is a launcher too: the end-to-end suite must
    # run Tala as the image does.
    playwright = (REPO_ROOT / "apps" / "web" / "playwright.config.ts").read_text()
    uvicorn_lines = [line for line in playwright.splitlines() if "uvicorn " in line]
    assert uvicorn_lines and all("--no-proxy-headers" in line for line in uvicorn_lines)


async def _serve_and_ask(proxy_headers: bool) -> int:
    from tala_api.main import app

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = uvicorn.Server(
        uvicorn.Config(
            app, host="127.0.0.1", port=port, proxy_headers=proxy_headers, log_level="warning"
        )
    )
    task = asyncio.create_task(server.serve())
    try:
        while not server.started:
            await asyncio.sleep(0.01)
        async with httpx.AsyncClient() as real:
            response = await real.get(
                f"http://127.0.0.1:{port}/api/access-tokens",
                headers={"host": "localhost", "x-forwarded-for": "192.0.2.10"},
            )
        return response.status_code
    finally:
        server.should_exit = True
        await task


async def test_forwarded_for_does_not_change_the_peer_at_the_server(trust: None) -> None:
    # A real Uvicorn server on loopback, trusting only the proxy's address. The
    # client is 127.0.0.1 and claims 192.0.2.10 in X-Forwarded-For.
    config.use_settings(_trusting("192.0.2.10/32"))
    assert await _serve_and_ask(proxy_headers=False) == 401
    # Control: Uvicorn's default would have believed the header.
    assert await _serve_and_ask(proxy_headers=True) == 200
