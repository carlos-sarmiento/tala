from __future__ import annotations

from copy import deepcopy
from datetime import date

import httpx
import pytest

from tala_api.config import get_settings

pytestmark = pytest.mark.anyio


async def test_health_is_public(client: httpx.AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_openapi_schema_and_interactive_docs_are_public(client: httpx.AsyncClient) -> None:
    schema = await client.get("/api/openapi.json")
    swagger = await client.get("/api/docs")
    redoc = await client.get("/api/redoc")

    assert schema.status_code == 200
    assert schema.json()["info"] == {
        "title": "Tala API",
        "version": "1.0.0",
    }
    assert "/api/habits" in schema.json()["paths"]
    assert schema.json()["paths"]["/api/context"]["get"]["operationId"] == "get_context"
    assert schema.json()["paths"]["/api/habits"]["get"]["operationId"] == "list_habits"
    assert schema.json()["paths"]["/api/habits"]["get"]["tags"] == ["habits"]
    assert schema.json()["paths"]["/api/stats"]["get"]["tags"] == ["analytics"]
    assert "/mcp" not in schema.json()["paths"]
    assert swagger.status_code == 200
    assert "/api/openapi.json" in swagger.text
    assert redoc.status_code == 200
    assert "/api/openapi.json" in redoc.text


async def test_api_requires_bearer_token(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/context")
    assert response.status_code == 401
    assert response.json()["code"] == "unauthorized"


async def test_ui_can_create_list_use_and_revoke_multiple_api_tokens(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    first = await client.post(
        "/api/access-tokens", headers=proxy_headers, json={"name": "Home Assistant"}
    )
    second = await client.post(
        "/api/access-tokens", headers=proxy_headers, json={"name": "Automation client"}
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["token"].startswith("tala_")
    assert second.json()["token"] != first.json()["token"]

    listed = await client.get("/api/access-tokens", headers=proxy_headers)
    assert listed.status_code == 200
    assert {token["name"] for token in listed.json()} >= {
        "Home Assistant",
        "Automation client",
    }
    assert all("token" not in token for token in listed.json())

    bearer_headers = {"Authorization": f"Bearer {first.json()['token']}"}
    context = await client.get("/api/context", headers=bearer_headers)
    home_assistant = await client.get(
        "/api/home-assistant/snapshot?stats_days=30", headers=bearer_headers
    )
    token_management = await client.get("/api/access-tokens", headers=bearer_headers)
    assert context.status_code == 200
    assert home_assistant.status_code == 200
    assert token_management.status_code == 401

    revoked = await client.delete(
        f"/api/access-tokens/{first.json()['id']}", headers=proxy_headers
    )
    denied = await client.get("/api/context", headers=bearer_headers)
    still_allowed = await client.get(
        "/api/context", headers={"Authorization": f"Bearer {second.json()['token']}"}
    )
    assert revoked.status_code == 204
    assert denied.status_code == 401
    assert still_allowed.status_code == 200


async def test_api_token_names_are_unique(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    first = await client.post(
        "/api/access-tokens", headers=proxy_headers, json={"name": "Duplicate name"}
    )
    duplicate = await client.post(
        "/api/access-tokens", headers=proxy_headers, json={"name": "Duplicate name"}
    )

    assert first.status_code == 201
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "conflict"


async def test_home_assistant_api_accepts_a_managed_api_token(
    client: httpx.AsyncClient,
    proxy_headers: dict[str, str],
    home_assistant_headers: dict[str, str],
) -> None:
    denied = await client.get("/api/home-assistant/snapshot")
    proxy_access = await client.get("/api/home-assistant/snapshot", headers=proxy_headers)
    allowed = await client.get(
        "/api/home-assistant/snapshot?stats_days=30", headers=home_assistant_headers
    )

    assert denied.status_code == 401
    assert proxy_access.status_code == 200
    assert allowed.status_code == 200
    assert allowed.json()["stats_days"] == 30
    assert len(allowed.json()["habits"]) == 9
    assert allowed.json()["context"]["profile"]["timezone"] == "America/Chicago"


async def test_auth_can_be_disabled_only_by_explicit_deployment_setting(
    client: httpx.AsyncClient,
) -> None:
    settings = get_settings()
    previous = settings.disable_auth
    settings.disable_auth = True
    try:
        api = await client.get("/api/context")
        mcp = await client.get("/mcp")
    finally:
        settings.disable_auth = previous

    assert api.status_code == 200
    assert mcp.status_code == 200


async def test_seeded_context_and_entries(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    context = await client.get("/api/context", headers=proxy_headers)
    habits = await client.get("/api/habits", headers=proxy_headers)
    entries = await client.get(
        "/api/entries?from=2026-06-30&to=2026-07-27",
        headers=proxy_headers,
    )

    assert context.status_code == 200
    assert date.fromisoformat(context.json()["today"])
    assert habits.status_code == 200
    assert len(habits.json()) == 9
    assert habits.json()[0]["name"] == "Exercise"
    assert entries.status_code == 200
    assert len(entries.json()["entries"]) == 209


async def test_numeric_zero_and_time_normalization_persist(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    habits = (await client.get("/api/habits", headers=proxy_headers)).json()
    water_id = next(habit["id"] for habit in habits if habit["name"] == "Water")
    wake_id = next(habit["id"] for habit in habits if habit["name"] == "Wake up")

    zero = await client.put(
        f"/api/habits/{water_id}/entries/2026-07-27",
        headers=proxy_headers,
        json={"numeric_value": "0", "note": "intentional"},
    )
    wake = await client.put(
        f"/api/habits/{wake_id}/entries/2026-07-27",
        headers=proxy_headers,
        json={"time_value": "730"},
    )

    assert zero.status_code == 200
    assert zero.json()["numeric_value"] == "0.0000"
    assert zero.json()["note"] == "intentional"
    assert wake.status_code == 200
    assert wake.json()["time_value"] == "07:30"


async def test_repeated_entry_updates_are_last_write_wins(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    habits = (await client.get("/api/habits", headers=proxy_headers)).json()
    water_id = next(habit["id"] for habit in habits if habit["name"] == "Water")
    first = await client.put(
        f"/api/habits/{water_id}/entries/2026-07-26",
        headers=proxy_headers,
        json={"numeric_value": "7"},
    )
    second = await client.put(
        f"/api/habits/{water_id}/entries/2026-07-26",
        headers=proxy_headers,
        json={"numeric_value": "9"},
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["numeric_value"] == "9.0000"


async def test_home_assistant_value_update_preserves_note_unless_explicitly_cleared(
    client: httpx.AsyncClient,
    proxy_headers: dict[str, str],
    home_assistant_headers: dict[str, str],
) -> None:
    habits = (await client.get("/api/habits", headers=proxy_headers)).json()
    water_id = next(habit["id"] for habit in habits if habit["name"] == "Water")
    initial = await client.put(
        f"/api/habits/{water_id}/entries/2026-07-24",
        headers=proxy_headers,
        json={"numeric_value": "7", "note": "keep me"},
    )
    updated = await client.patch(
        f"/api/home-assistant/habits/{water_id}/entries/2026-07-24",
        headers=home_assistant_headers,
        json={"numeric_value": "9"},
    )
    cleared = await client.patch(
        f"/api/home-assistant/habits/{water_id}/entries/2026-07-24",
        headers=home_assistant_headers,
        json={"numeric_value": "10", "note": None},
    )

    assert initial.status_code == 200
    assert updated.status_code == 200
    assert updated.json()["numeric_value"] == "9.0000"
    assert updated.json()["note"] == "keep me"
    assert cleared.status_code == 200
    assert cleared.json()["note"] is None


async def test_excluded_weekday_rejects_write(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    habits = (await client.get("/api/habits", headers=proxy_headers)).json()
    exercise_id = next(habit["id"] for habit in habits if habit["name"] == "Exercise")
    response = await client.put(
        f"/api/habits/{exercise_id}/entries/2026-07-26",
        headers=proxy_headers,
        json={"boolean_state": "done"},
    )
    assert response.status_code == 409
    assert response.json()["code"] == "excluded_day"


async def test_mcp_boundary_is_separate(
    client: httpx.AsyncClient, mcp_headers: dict[str, str]
) -> None:
    denied = await client.get("/mcp")
    allowed = await client.get("/mcp", headers=mcp_headers)
    assert denied.status_code == 401
    assert allowed.status_code == 200
    assert allowed.json()["transport"] == "streamable-http"


async def test_select_entries_stats_and_charts(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    habits = (await client.get("/api/habits", headers=proxy_headers)).json()
    mood = next(habit for habit in habits if habit["name"] == "Mood")
    great = next(option for option in mood["select_options"] if option["label"] == "Great")
    saved = await client.put(
        f"/api/habits/{mood['id']}/entries/2026-07-27",
        headers=proxy_headers,
        json={"selected_option_ids": [great["id"]], "note": "Strong day"},
    )
    stats = await client.get("/api/stats?from=2026-06-30&to=2026-07-27", headers=proxy_headers)
    charts = await client.get("/api/charts", headers=proxy_headers)

    assert saved.status_code == 200
    assert saved.json()["selected_option_ids"] == [great["id"]]
    assert stats.status_code == 200
    assert stats.json()["tracking_rate"] > 0
    assert any(habit["name"] == "Steps" for habit in stats.json()["habits"])
    assert charts.status_code == 200
    assert {chart["type"] for chart in charts.json()} == {"line", "heatmap", "span"}


async def test_habit_management_and_backup_round_trip(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    sections = (await client.get("/api/sections", headers=proxy_headers)).json()
    created = await client.post(
        "/api/habits",
        headers=proxy_headers,
        json={
            "section_id": sections[0]["id"],
            "name": "Energy",
            "type": "select",
            "color": "#2563eb",
            "select_options": [
                {"label": "High", "color": "#16a34a", "sort_order": 0},
                {"label": "Low", "color": "#dc2626", "sort_order": 1},
            ],
        },
    )
    assert created.status_code == 201
    assert len(created.json()["select_options"]) == 2

    snapshot = await client.get("/api/export/json", headers=proxy_headers)
    csv_export = await client.get("/api/export/csv", headers=proxy_headers)
    imported = await client.post("/api/import/json", headers=proxy_headers, json=snapshot.json())
    assert snapshot.status_code == 200
    assert snapshot.json()["version"] == 1
    assert "api_tokens" not in snapshot.json()
    assert csv_export.status_code == 200
    assert "habit,date" not in csv_export.text
    assert "date,habit_id,habit" in csv_export.text
    assert imported.status_code == 200
    assert imported.json()["imported_habits"] == len(snapshot.json()["habits"])


async def test_habit_configuration_rejects_mismatched_goals_and_bands(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    section = (await client.get("/api/sections", headers=proxy_headers)).json()[0]
    invalid_goal = await client.post(
        "/api/habits",
        headers=proxy_headers,
        json={
            "section_id": section["id"],
            "name": "Invalid goal",
            "type": "numeric",
            "color": "#2563eb",
            "numeric_goal": "8",
            "goal_operator": "before",
        },
    )
    invalid_bands = await client.post(
        "/api/habits",
        headers=proxy_headers,
        json={
            "section_id": section["id"],
            "name": "Invalid bands",
            "type": "numeric",
            "color": "#2563eb",
            "conditional_styling_enabled": True,
            "conditional_bands": [
                {"upper_numeric": "5", "color": "#fee2e2", "sort_order": 0}
            ],
        },
    )

    assert invalid_goal.status_code == 422
    assert invalid_bands.status_code == 422


async def test_mcp_protocol_lists_and_calls_tools(
    client: httpx.AsyncClient, mcp_headers: dict[str, str]
) -> None:
    initialized = await client.post(
        "/mcp",
        headers=mcp_headers,
        json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
    )
    listed = await client.post(
        "/mcp",
        headers=mcp_headers,
        json={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    )
    called = await client.post(
        "/mcp",
        headers=mcp_headers,
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "get_account_context", "arguments": {}},
        },
    )
    assert initialized.json()["result"]["serverInfo"]["name"] == "tala"
    assert len(listed.json()["result"]["tools"]) == 11
    assert called.json()["result"]["structuredContent"]["profile"]["timezone"] == (
        "America/Chicago"
    )


async def test_mcp_write_tools_and_invalid_calls(
    client: httpx.AsyncClient,
    mcp_headers: dict[str, str],
    proxy_headers: dict[str, str],
) -> None:
    habits = (await client.get("/api/habits", headers=proxy_headers)).json()
    water = next(habit for habit in habits if habit["name"] == "Water")
    logged = await client.post(
        "/mcp",
        headers=mcp_headers,
        json={
            "jsonrpc": "2.0",
            "id": 10,
            "method": "tools/call",
            "params": {
                "name": "log_entry",
                "arguments": {
                    "habit_id": water["id"],
                    "date": "2026-07-25",
                    "numeric_value": 8,
                    "note": "written through MCP",
                },
            },
        },
    )
    assert logged.json()["result"]["structuredContent"]["numeric_value"] == "8.0000"

    cleared = await client.post(
        "/mcp",
        headers=mcp_headers,
        json={
            "jsonrpc": "2.0",
            "id": 11,
            "method": "tools/call",
            "params": {
                "name": "clear_entry",
                "arguments": {"habit_id": water["id"], "date": "2026-07-25"},
            },
        },
    )
    assert cleared.json()["result"]["structuredContent"]["cleared"] is True

    sections = (await client.get("/api/sections", headers=proxy_headers)).json()
    created = await client.post(
        "/mcp",
        headers=mcp_headers,
        json={
            "jsonrpc": "2.0",
            "id": 12,
            "method": "tools/call",
            "params": {
                "name": "create_habit",
                "arguments": {
                    "section_id": sections[0]["id"],
                    "name": "MCP journal",
                    "type": "boolean",
                    "color": "#7c3aed",
                },
            },
        },
    )
    assert created.json()["result"]["structuredContent"]["name"] == "MCP journal"

    invalid = await client.post(
        "/mcp",
        headers=mcp_headers,
        json={
            "jsonrpc": "2.0",
            "id": 13,
            "method": "tools/call",
            "params": {"name": "archive_habit", "arguments": {}},
        },
    )
    assert invalid.json()["error"]["code"] == -32602
    assert "Unknown MCP tool" in invalid.json()["error"]["message"]


async def test_backup_round_trip_and_invalid_import_rolls_back(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    before = (await client.get("/api/export/json", headers=proxy_headers)).json()
    imported = await client.post("/api/import/json", headers=proxy_headers, json=before)
    after = (await client.get("/api/export/json", headers=proxy_headers)).json()

    assert imported.status_code == 200
    for collection in ("profiles", "sections", "habits", "entries", "charts"):
        assert after[collection] == before[collection]

    corrupted = deepcopy(before)
    corrupted["habits"][0]["section_id"] = "00000000-0000-0000-0000-000000000000"
    rejected = await client.post("/api/import/json", headers=proxy_headers, json=corrupted)
    restored = (await client.get("/api/export/json", headers=proxy_headers)).json()

    assert rejected.status_code == 400
    assert rejected.json()["code"] == "invalid_backup"
    for collection in ("profiles", "sections", "habits", "entries", "charts"):
        assert restored[collection] == before[collection]


async def test_csv_includes_state_goal_result_and_notes(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    exported = await client.get("/api/export/csv", headers=proxy_headers)

    assert exported.status_code == 200
    header = exported.text.splitlines()[0]
    assert "state" in header
    assert "goal_met" in header
    assert "note" in header
    assert ",true," in exported.text or ",false," in exported.text
