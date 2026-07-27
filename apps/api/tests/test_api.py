from __future__ import annotations

from datetime import date

import httpx
import pytest

pytestmark = pytest.mark.anyio


async def test_health_is_public(client: httpx.AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_browser_api_requires_access_token(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/context")
    assert response.status_code == 401
    assert response.json()["code"] == "unauthorized"


async def test_seeded_context_and_entries(
    client: httpx.AsyncClient, web_headers: dict[str, str]
) -> None:
    context = await client.get("/api/context", headers=web_headers)
    habits = await client.get("/api/habits", headers=web_headers)
    entries = await client.get(
        "/api/entries?from=2026-06-30&to=2026-07-27",
        headers=web_headers,
    )

    assert context.status_code == 200
    assert date.fromisoformat(context.json()["today"])
    assert habits.status_code == 200
    assert len(habits.json()) == 9
    assert habits.json()[0]["name"] == "Exercise"
    assert entries.status_code == 200
    assert len(entries.json()["entries"]) == 209


async def test_numeric_zero_and_time_normalization_persist(
    client: httpx.AsyncClient, web_headers: dict[str, str]
) -> None:
    habits = (await client.get("/api/habits", headers=web_headers)).json()
    water_id = next(habit["id"] for habit in habits if habit["name"] == "Water")
    wake_id = next(habit["id"] for habit in habits if habit["name"] == "Wake up")

    zero = await client.put(
        f"/api/habits/{water_id}/entries/2026-07-27",
        headers=web_headers,
        json={"numeric_value": "0", "note": "intentional"},
    )
    wake = await client.put(
        f"/api/habits/{wake_id}/entries/2026-07-27",
        headers=web_headers,
        json={"time_value": "730"},
    )

    assert zero.status_code == 200
    assert zero.json()["numeric_value"] == "0.0000"
    assert zero.json()["note"] == "intentional"
    assert wake.status_code == 200
    assert wake.json()["time_value"] == "07:30"


async def test_excluded_weekday_rejects_write(
    client: httpx.AsyncClient, web_headers: dict[str, str]
) -> None:
    habits = (await client.get("/api/habits", headers=web_headers)).json()
    exercise_id = next(habit["id"] for habit in habits if habit["name"] == "Exercise")
    response = await client.put(
        f"/api/habits/{exercise_id}/entries/2026-07-26",
        headers=web_headers,
        json={"boolean_state": "done"},
    )
    assert response.status_code == 409
    assert response.json()["code"] == "excluded_day"


async def test_mcp_boundary_is_separate(client: httpx.AsyncClient) -> None:
    denied = await client.get("/mcp")
    allowed = await client.get(
        "/mcp",
        headers={"Authorization": "Bearer test-mcp-token-0123456789"},
    )
    assert denied.status_code == 401
    assert allowed.status_code == 200
    assert allowed.json()["transport"] == "streamable-http"
