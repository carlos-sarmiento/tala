from __future__ import annotations

from copy import deepcopy
from datetime import date, timedelta

import httpx
import pytest

from tala_api.config import get_settings

pytestmark = pytest.mark.anyio


async def _habits_by_name(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> dict[str, dict]:
    habits = (await client.get("/api/habits", headers=proxy_headers)).json()
    return {habit["name"]: habit for habit in habits}


async def _today(client: httpx.AsyncClient, proxy_headers: dict[str, str]) -> date:
    context = await client.get("/api/context", headers=proxy_headers)
    return date.fromisoformat(context.json()["today"])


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

    assert invalid_goal.status_code == 400
    assert invalid_goal.json()["code"] == "validation_error"
    assert invalid_bands.status_code == 400
    assert invalid_bands.json()["code"] == "validation_error"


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
    assert invalid.json()["error"]["code"] == -32601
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


async def test_reorder_habits_moves_habits_and_rejects_unknown_section(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    sections = (await client.get("/api/sections", headers=proxy_headers)).json()
    habits = await _habits_by_name(client, proxy_headers)
    exercise = habits["Exercise"]
    target = next(section for section in sections if section["id"] != exercise["section_id"])

    reordered = await client.post(
        "/api/habits/reorder",
        headers=proxy_headers,
        json={"habits": [{"id": exercise["id"], "section_id": target["id"], "sort_order": 5}]},
    )
    assert reordered.status_code == 200
    moved = next(habit for habit in reordered.json() if habit["id"] == exercise["id"])
    assert moved["section_id"] == target["id"]
    assert moved["sort_order"] == 5

    bad_section = await client.post(
        "/api/habits/reorder",
        headers=proxy_headers,
        json={
            "habits": [
                {
                    "id": exercise["id"],
                    "section_id": "00000000-0000-0000-0000-000000000000",
                    "sort_order": 0,
                }
            ]
        },
    )
    assert bad_section.status_code == 404
    assert bad_section.json()["code"] == "section_not_found"


async def test_note_only_put_preserves_existing_value(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    water = (await _habits_by_name(client, proxy_headers))["Water"]
    valued = await client.put(
        f"/api/habits/{water['id']}/entries/2026-07-23",
        headers=proxy_headers,
        json={"numeric_value": "6"},
    )
    note_only = await client.put(
        f"/api/habits/{water['id']}/entries/2026-07-23",
        headers=proxy_headers,
        json={"note": "felt good"},
    )

    assert valued.status_code == 200
    assert note_only.status_code == 200
    assert note_only.json()["numeric_value"] == "6.0000"
    assert note_only.json()["note"] == "felt good"


async def test_patch_profile_rejects_unknown_timezone(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    rejected = await client.patch(
        "/api/profile", headers=proxy_headers, json={"timezone": "Mars/Phobos"}
    )
    unchanged = await client.get("/api/context", headers=proxy_headers)

    assert rejected.status_code == 400
    assert rejected.json()["code"] == "invalid_timezone"
    assert unchanged.json()["profile"]["timezone"] == "America/Chicago"


async def test_patch_habit_and_section_update_fields(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    sections = (await client.get("/api/sections", headers=proxy_headers)).json()
    habits = await _habits_by_name(client, proxy_headers)

    section = await client.patch(
        f"/api/sections/{sections[0]['id']}",
        headers=proxy_headers,
        json={"name": "Renamed section", "collapsed": True},
    )
    habit = await client.patch(
        f"/api/habits/{habits['Meditate']['id']}",
        headers=proxy_headers,
        json={"name": "Meditation", "priority": False},
    )
    invalid_weekdays = await client.patch(
        f"/api/habits/{habits['Meditate']['id']}",
        headers=proxy_headers,
        json={"active_weekdays": []},
    )

    assert section.status_code == 200
    assert section.json()["name"] == "Renamed section"
    assert section.json()["collapsed"] is True
    assert habit.status_code == 200
    assert habit.json()["name"] == "Meditation"
    assert habit.json()["priority"] is False
    assert invalid_weekdays.status_code == 400
    assert invalid_weekdays.json()["code"] == "invalid_weekdays"


async def test_rest_clear_entry_removes_the_row(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    water = (await _habits_by_name(client, proxy_headers))["Water"]
    await client.put(
        f"/api/habits/{water['id']}/entries/2026-07-22",
        headers=proxy_headers,
        json={"numeric_value": "4"},
    )
    cleared = await client.delete(
        f"/api/habits/{water['id']}/entries/2026-07-22", headers=proxy_headers
    )
    entries = await client.get(
        "/api/entries?from=2026-07-22&to=2026-07-22", headers=proxy_headers
    )

    assert cleared.status_code == 204
    assert all(entry["habit_id"] != water["id"] for entry in entries.json()["entries"])


async def test_chart_create_patch_and_delete(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    created = await client.post(
        "/api/charts",
        headers=proxy_headers,
        json={"name": "Custom chart", "type": "line", "range_kind": "7d", "config": {}},
    )
    assert created.status_code == 201
    chart_id = created.json()["id"]

    patched = await client.patch(
        f"/api/charts/{chart_id}",
        headers=proxy_headers,
        json={"name": "Renamed chart", "range_kind": "90d"},
    )
    deleted = await client.delete(f"/api/charts/{chart_id}", headers=proxy_headers)
    missing = await client.patch(
        f"/api/charts/{chart_id}", headers=proxy_headers, json={"name": "Gone"}
    )

    assert patched.status_code == 200
    assert patched.json()["name"] == "Renamed chart"
    assert patched.json()["range_kind"] == "90d"
    assert deleted.status_code == 204
    assert missing.status_code == 404
    assert missing.json()["code"] == "chart_not_found"


async def test_list_entries_rejects_inverted_range(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    response = await client.get(
        "/api/entries?from=2026-07-27&to=2026-06-30", headers=proxy_headers
    )
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_date_range"


async def test_time_conditional_bands_must_increase(
    client: httpx.AsyncClient, proxy_headers: dict[str, str]
) -> None:
    section = (await client.get("/api/sections", headers=proxy_headers)).json()[0]
    descending = await client.post(
        "/api/habits",
        headers=proxy_headers,
        json={
            "section_id": section["id"],
            "name": "Bad time bands",
            "type": "time",
            "color": "#2563eb",
            "conditional_styling_enabled": True,
            "conditional_bands": [
                {"upper_time": "22:00", "color": "#fee2e2", "sort_order": 0},
                {"upper_time": "06:00", "color": "#fef3c7", "sort_order": 1},
                {"upper_time": None, "color": "#dcfce7", "sort_order": 2},
            ],
        },
    )
    assert descending.status_code == 400
    assert descending.json()["code"] == "validation_error"

    created = await client.post(
        "/api/habits",
        headers=proxy_headers,
        json={
            "section_id": section["id"],
            "name": "Good time bands",
            "type": "time",
            "color": "#2563eb",
            "conditional_styling_enabled": True,
            "conditional_bands": [
                {"upper_time": "06:00", "color": "#fee2e2", "sort_order": 0},
                {"upper_time": "22:00", "color": "#fef3c7", "sort_order": 1},
                {"upper_time": None, "color": "#dcfce7", "sort_order": 2},
            ],
        },
    )
    assert created.status_code == 201
    patched = await client.patch(
        f"/api/habits/{created.json()['id']}",
        headers=proxy_headers,
        json={
            "conditional_bands": [
                {"upper_time": "22:00", "color": "#fee2e2", "sort_order": 0},
                {"upper_time": "06:00", "color": "#fef3c7", "sort_order": 1},
                {"upper_time": None, "color": "#dcfce7", "sort_order": 2},
            ]
        },
    )
    assert patched.status_code == 400
    assert patched.json()["code"] == "invalid_bands"


async def test_future_dated_writes_are_rejected_on_every_surface(
    client: httpx.AsyncClient,
    proxy_headers: dict[str, str],
    mcp_headers: dict[str, str],
    home_assistant_headers: dict[str, str],
) -> None:
    water = (await _habits_by_name(client, proxy_headers))["Water"]
    future = await _today(client, proxy_headers) + timedelta(days=5)

    rest = await client.put(
        f"/api/habits/{water['id']}/entries/{future.isoformat()}",
        headers=proxy_headers,
        json={"numeric_value": "8"},
    )
    home_assistant = await client.patch(
        f"/api/home-assistant/habits/{water['id']}/entries/{future.isoformat()}",
        headers=home_assistant_headers,
        json={"numeric_value": "8"},
    )
    mcp = await client.post(
        "/mcp",
        headers=mcp_headers,
        json={
            "jsonrpc": "2.0",
            "id": 40,
            "method": "tools/call",
            "params": {
                "name": "log_entry",
                "arguments": {
                    "habit_id": water["id"],
                    "date": future.isoformat(),
                    "numeric_value": 8,
                },
            },
        },
    )

    assert rest.status_code == 400
    assert rest.json()["code"] == "future_date"
    assert home_assistant.status_code == 400
    assert home_assistant.json()["code"] == "future_date"
    assert mcp.json()["error"]["code"] == -32602
    assert "future" in mcp.json()["error"]["message"].lower()


async def test_home_assistant_clear_verifies_habit_exists(
    client: httpx.AsyncClient,
    proxy_headers: dict[str, str],
    home_assistant_headers: dict[str, str],
) -> None:
    water = (await _habits_by_name(client, proxy_headers))["Water"]
    missing_habit = await client.delete(
        "/api/home-assistant/habits/00000000-0000-0000-0000-000000000000/entries/2026-07-20",
        headers=home_assistant_headers,
    )
    missing_entry = await client.delete(
        f"/api/home-assistant/habits/{water['id']}/entries/2026-07-19",
        headers=home_assistant_headers,
    )

    assert missing_habit.status_code == 404
    assert missing_habit.json()["code"] == "habit_not_found"
    assert missing_entry.status_code == 204


async def test_mcp_error_codes_and_argument_validation(
    client: httpx.AsyncClient,
    mcp_headers: dict[str, str],
    proxy_headers: dict[str, str],
) -> None:
    water = (await _habits_by_name(client, proxy_headers))["Water"]

    async def call(id_: int, name: str, arguments: dict) -> dict:
        response = await client.post(
            "/mcp",
            headers=mcp_headers,
            json={
                "jsonrpc": "2.0",
                "id": id_,
                "method": "tools/call",
                "params": {"name": name, "arguments": arguments},
            },
        )
        return response.json()

    not_found = await call(
        50, "get_entries", {"habit_id": "00000000-0000-0000-0000-000000000000",
                            "from": "2026-07-01", "to": "2026-07-10"}
    )
    missing_arg = await call(51, "get_all_entries", {"from": "2026-07-01"})
    range_too_large = await call(
        52, "get_all_entries", {"from": "2000-01-01", "to": "2100-01-01"}
    )
    unknown_field = await call(
        53,
        "log_entry",
        {"habit_id": water["id"], "date": "2026-07-18", "note": "x", "numeric": 8},
    )

    assert not_found["error"]["code"] == -32001
    assert missing_arg["error"]["code"] == -32602
    assert missing_arg["error"]["message"] == "missing required argument: to"
    assert range_too_large["error"]["code"] == -32602
    assert "cannot exceed" in range_too_large["error"]["message"]
    assert unknown_field["error"]["code"] == -32602
    assert "numeric" in unknown_field["error"]["message"]


async def test_mcp_reads_are_audit_logged(
    client: httpx.AsyncClient,
    mcp_headers: dict[str, str],
) -> None:
    import logging

    messages: list[str] = []

    class Collector(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            messages.append(record.getMessage())

    logger = logging.getLogger("tala.mcp.audit")
    handler = Collector(level=logging.INFO)
    logger.addHandler(handler)
    previous_level = logger.level
    previous_disabled = logger.disabled
    logger.setLevel(logging.INFO)
    logger.disabled = False
    try:
        await client.post(
            "/mcp",
            headers=mcp_headers,
            json={
                "jsonrpc": "2.0",
                "id": 60,
                "method": "tools/call",
                "params": {
                    "name": "get_all_entries",
                    "arguments": {"from": "2026-07-01", "to": "2026-07-10"},
                },
            },
        )
    finally:
        logger.removeHandler(handler)
        logger.setLevel(previous_level)
        logger.disabled = previous_disabled

    assert any("mcp_read tool=get_all_entries from=2026-07-01 to=2026-07-10" in m for m in messages)


async def test_unhandled_errors_return_the_problem_envelope(
    proxy_headers: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from tala_api import routes
    from tala_api.main import app

    def boom(_session: object) -> None:
        raise RuntimeError("boom secret internals")

    monkeypatch.setattr(routes, "get_profile", boom)
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as raw_client:
        response = await raw_client.get("/api/context", headers=proxy_headers)

    assert response.status_code == 500
    assert response.json()["code"] == "internal_error"
    assert "boom" not in response.text
