from __future__ import annotations

from datetime import date, timedelta

import httpx
import pytest

# A Host that is not in the test trusted-proxy config, so requests carrying it are
# treated as direct (non-proxy) clients and must authenticate with a bearer token.
EXTERNAL_HOST = "external.invalid"

pytestmark = pytest.mark.anyio


async def _habits_by_name(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> dict[str, dict]:
    habits = (await client.get("/api/habits", headers=trusted_headers)).json()
    return {habit["name"]: habit for habit in habits}


async def _today(client: httpx.AsyncClient, trusted_headers: dict[str, str]) -> date:
    context = await client.get("/api/context", headers=trusted_headers)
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
    document = schema.json()
    # The version is stamped at image build time and reports "dev" otherwise.
    assert document["info"] == {
        "title": "Tala API",
        "version": "dev",
    }
    assert "/api/habits" in document["paths"]
    assert document["paths"]["/api/context"]["get"]["operationId"] == "get_context"
    assert document["paths"]["/api/habits"]["get"]["operationId"] == "list_habits"
    assert document["paths"]["/api/habits"]["get"]["tags"] == ["habits"]
    assert document["paths"]["/api/stats"]["get"]["tags"] == ["analytics"]
    assert "/mcp" not in document["paths"]
    # INT-2: bearer auth is modeled as a real security scheme, not a per-operation
    # Authorization header parameter.
    assert document["components"]["securitySchemes"]["HTTPBearer"] == {
        "type": "http",
        "scheme": "bearer",
    }
    assert document["paths"]["/api/context"]["get"]["security"] == [{"HTTPBearer": []}]
    for operation in document["paths"].values():
        for method in operation.values():
            parameter_names = {param["name"] for param in method.get("parameters", [])}
            assert "authorization" not in parameter_names
    assert swagger.status_code == 200
    assert "/api/openapi.json" in swagger.text
    assert redoc.status_code == 200
    assert "/api/openapi.json" in redoc.text


async def test_direct_client_requires_bearer_token(
    client: httpx.AsyncClient, external_headers: dict[str, str]
) -> None:
    # A non-proxy request without a token is rejected with a bearer challenge.
    response = await client.get("/api/context", headers=external_headers)
    assert response.status_code == 401
    assert response.json()["code"] == "unauthorized"
    assert response.headers["WWW-Authenticate"] == "Bearer"


async def test_trusted_proxy_requests_need_no_token(client: httpx.AsyncClient) -> None:
    # The default client Host is trusted, so no credentials are required.
    response = await client.get("/api/context")
    assert response.status_code == 200


async def test_invalid_bearer_is_rejected_even_from_the_trusted_proxy(
    client: httpx.AsyncClient,
) -> None:
    # A presented credential is always validated on its own merits: a request that
    # carries a bogus bearer token is rejected even when it arrives through the
    # trusted proxy. Otherwise a proxy route that forwards token-carrying requests
    # without interactive auth would accept any garbage bearer value.
    response = await client.get(
        "/api/context", headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert response.status_code == 401
    assert response.json()["code"] == "unauthorized"


async def test_ui_can_create_list_use_and_revoke_multiple_api_tokens(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    first = await client.post(
        "/api/access-tokens", headers=trusted_headers, json={"name": "Home Assistant"}
    )
    second = await client.post(
        "/api/access-tokens", headers=trusted_headers, json={"name": "Automation client"}
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["token"].startswith("tala_")
    assert second.json()["token"] != first.json()["token"]

    listed = await client.get("/api/access-tokens", headers=trusted_headers)
    assert listed.status_code == 200
    assert {token["name"] for token in listed.json()} >= {
        "Home Assistant",
        "Automation client",
    }
    assert all("token" not in token for token in listed.json())

    # Present the managed token from a direct (non-proxy) client so bearer auth
    # is exercised rather than the trusted-proxy shortcut.
    bearer_headers = {"Authorization": f"Bearer {first.json()['token']}", "host": EXTERNAL_HOST}
    context = await client.get("/api/context", headers=bearer_headers)
    home_assistant = await client.get(
        "/api/home-assistant/snapshot?stats_days=30", headers=bearer_headers
    )
    # Token management is trusted-proxy only: a managed token cannot mint or list tokens.
    token_management = await client.get("/api/access-tokens", headers=bearer_headers)
    assert context.status_code == 200
    assert home_assistant.status_code == 200
    assert token_management.status_code == 401

    revoked = await client.delete(
        f"/api/access-tokens/{first.json()['id']}", headers=trusted_headers
    )
    denied = await client.get("/api/context", headers=bearer_headers)
    still_allowed = await client.get(
        "/api/context",
        headers={"Authorization": f"Bearer {second.json()['token']}", "host": EXTERNAL_HOST},
    )
    assert revoked.status_code == 204
    assert denied.status_code == 401
    assert still_allowed.status_code == 200


async def test_api_token_names_are_unique(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    first = await client.post(
        "/api/access-tokens", headers=trusted_headers, json={"name": "Duplicate name"}
    )
    duplicate = await client.post(
        "/api/access-tokens", headers=trusted_headers, json={"name": "Duplicate name"}
    )

    assert first.status_code == 201
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "conflict"


async def test_api_token_records_last_used_on_authentication(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    created = await client.post(
        "/api/access-tokens", headers=trusted_headers, json={"name": "Usage tracked"}
    )
    assert created.status_code == 201
    assert created.json()["last_used_at"] is None

    token_id = created.json()["id"]

    def find_token(payload: list[dict]) -> dict:
        return next(token for token in payload if token["id"] == token_id)

    before = await client.get("/api/access-tokens", headers=trusted_headers)
    assert find_token(before.json())["last_used_at"] is None

    used = await client.get(
        "/api/context",
        headers={"Authorization": f"Bearer {created.json()['token']}", "host": EXTERNAL_HOST},
    )
    assert used.status_code == 200

    after = await client.get("/api/access-tokens", headers=trusted_headers)
    assert find_token(after.json())["last_used_at"] is not None


async def test_home_assistant_api_accepts_a_managed_api_token(
    client: httpx.AsyncClient,
    trusted_headers: dict[str, str],
    external_headers: dict[str, str],
    home_assistant_headers: dict[str, str],
) -> None:
    denied = await client.get("/api/home-assistant/snapshot", headers=external_headers)
    proxy_access = await client.get("/api/home-assistant/snapshot", headers=trusted_headers)
    allowed = await client.get(
        "/api/home-assistant/snapshot?stats_days=30", headers=home_assistant_headers
    )

    assert denied.status_code == 401
    assert proxy_access.status_code == 200
    assert allowed.status_code == 200
    assert allowed.json()["stats_days"] == 30
    assert len(allowed.json()["habits"]) == 9
    assert allowed.json()["context"]["profile"]["timezone"] == "America/Chicago"


async def test_access_token_management_is_trusted_proxy_only(
    client: httpx.AsyncClient,
    trusted_headers: dict[str, str],
    external_headers: dict[str, str],
) -> None:
    # A managed token can be created through the proxy, but cannot itself manage tokens.
    created = await client.post(
        "/api/access-tokens", headers=trusted_headers, json={"name": "Management probe"}
    )
    assert created.status_code == 201
    managed = {"Authorization": f"Bearer {created.json()['token']}", "host": EXTERNAL_HOST}

    proxy_list = await client.get("/api/access-tokens", headers=trusted_headers)
    managed_list = await client.get("/api/access-tokens", headers=managed)
    anonymous_list = await client.get("/api/access-tokens", headers=external_headers)

    assert proxy_list.status_code == 200
    assert managed_list.status_code == 401
    assert anonymous_list.status_code == 401


async def test_seeded_context_and_entries(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    context = await client.get("/api/context", headers=trusted_headers)
    habits = await client.get("/api/habits", headers=trusted_headers)
    entries = await client.get(
        "/api/entries?from=2026-06-30&to=2026-07-27",
        headers=trusted_headers,
    )

    assert context.status_code == 200
    assert date.fromisoformat(context.json()["today"])
    assert habits.status_code == 200
    assert len(habits.json()) == 9
    assert habits.json()[0]["name"] == "Exercise"
    assert entries.status_code == 200
    assert len(entries.json()["entries"]) == 209


async def test_numeric_zero_and_time_normalization_persist(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    habits = (await client.get("/api/habits", headers=trusted_headers)).json()
    water_id = next(habit["id"] for habit in habits if habit["name"] == "Water")
    wake_id = next(habit["id"] for habit in habits if habit["name"] == "Wake up")

    zero = await client.put(
        f"/api/habits/{water_id}/entries/2026-07-27",
        headers=trusted_headers,
        json={"numeric_value": "0", "note": "intentional"},
    )
    wake = await client.put(
        f"/api/habits/{wake_id}/entries/2026-07-27",
        headers=trusted_headers,
        json={"time_value": "730"},
    )

    assert zero.status_code == 200
    assert zero.json()["numeric_value"] == "0.0000"
    assert zero.json()["note"] == "intentional"
    assert wake.status_code == 200
    assert wake.json()["time_value"] == "07:30"


async def test_repeated_entry_updates_are_last_write_wins(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    habits = (await client.get("/api/habits", headers=trusted_headers)).json()
    water_id = next(habit["id"] for habit in habits if habit["name"] == "Water")
    first = await client.put(
        f"/api/habits/{water_id}/entries/2026-07-26",
        headers=trusted_headers,
        json={"numeric_value": "7"},
    )
    second = await client.put(
        f"/api/habits/{water_id}/entries/2026-07-26",
        headers=trusted_headers,
        json={"numeric_value": "9"},
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["numeric_value"] == "9.0000"


async def test_home_assistant_value_update_preserves_note_unless_explicitly_cleared(
    client: httpx.AsyncClient,
    trusted_headers: dict[str, str],
    home_assistant_headers: dict[str, str],
) -> None:
    habits = (await client.get("/api/habits", headers=trusted_headers)).json()
    water_id = next(habit["id"] for habit in habits if habit["name"] == "Water")
    initial = await client.put(
        f"/api/habits/{water_id}/entries/2026-07-24",
        headers=trusted_headers,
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


async def test_off_schedule_write_is_allowed(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    # A habit may be logged on a weekday outside its schedule (an off-schedule
    # completion). 2026-07-26 is not an active weekday for Exercise.
    habits = (await client.get("/api/habits", headers=trusted_headers)).json()
    exercise_id = next(habit["id"] for habit in habits if habit["name"] == "Exercise")
    response = await client.put(
        f"/api/habits/{exercise_id}/entries/2026-07-26",
        headers=trusted_headers,
        json={"boolean_state": "done"},
    )
    assert response.status_code == 200
    assert response.json()["boolean_state"] == "done"

    entries = await client.get(
        "/api/entries?from=2026-07-26&to=2026-07-26", headers=trusted_headers
    )
    logged = [e for e in entries.json()["entries"] if e["habit_id"] == exercise_id]
    assert logged and logged[0]["boolean_state"] == "done"


async def test_mcp_boundary_is_separate(
    client: httpx.AsyncClient,
    mcp_headers: dict[str, str],
    trusted_headers: dict[str, str],
) -> None:
    # MCP has its own dedicated token; neither an anonymous request nor a managed
    # REST token (even through the trusted proxy) may reach it.
    created = await client.post(
        "/api/access-tokens", headers=trusted_headers, json={"name": "MCP boundary probe"}
    )
    managed = {"Authorization": f"Bearer {created.json()['token']}"}

    denied = await client.get("/mcp")
    managed_denied = await client.get("/mcp", headers=managed)
    allowed = await client.get("/mcp", headers=mcp_headers)
    assert denied.status_code == 401
    assert managed_denied.status_code == 401
    assert allowed.status_code == 200
    assert allowed.json()["transport"] == "streamable-http"


async def test_select_entries_stats_and_charts(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    habits = (await client.get("/api/habits", headers=trusted_headers)).json()
    mood = next(habit for habit in habits if habit["name"] == "Mood")
    great = next(option for option in mood["select_options"] if option["label"] == "Great")
    saved = await client.put(
        f"/api/habits/{mood['id']}/entries/2026-07-27",
        headers=trusted_headers,
        json={"selected_option_ids": [great["id"]], "note": "Strong day"},
    )
    stats = await client.get("/api/stats?from=2026-06-30&to=2026-07-27", headers=trusted_headers)
    charts = await client.get("/api/charts", headers=trusted_headers)

    assert saved.status_code == 200
    assert saved.json()["selected_option_ids"] == [great["id"]]
    assert stats.status_code == 200
    assert stats.json()["tracking_rate"] > 0
    assert any(habit["name"] == "Steps" for habit in stats.json()["habits"])
    assert charts.status_code == 200
    assert {chart["type"] for chart in charts.json()} == {"line", "heatmap", "span"}


async def test_habit_management_creates_select_habit(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    sections = (await client.get("/api/sections", headers=trusted_headers)).json()
    created = await client.post(
        "/api/habits",
        headers=trusted_headers,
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


async def test_habit_configuration_rejects_mismatched_goals_and_bands(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    section = (await client.get("/api/sections", headers=trusted_headers)).json()[0]
    invalid_goal = await client.post(
        "/api/habits",
        headers=trusted_headers,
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
        headers=trusted_headers,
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
    trusted_headers: dict[str, str],
) -> None:
    habits = (await client.get("/api/habits", headers=trusted_headers)).json()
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

    sections = (await client.get("/api/sections", headers=trusted_headers)).json()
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


async def test_reorder_habits_moves_habits_and_rejects_unknown_section(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    sections = (await client.get("/api/sections", headers=trusted_headers)).json()
    habits = await _habits_by_name(client, trusted_headers)
    exercise = habits["Exercise"]
    target = next(section for section in sections if section["id"] != exercise["section_id"])

    reordered = await client.post(
        "/api/habits/reorder",
        headers=trusted_headers,
        json={"habits": [{"id": exercise["id"], "section_id": target["id"], "sort_order": 5}]},
    )
    assert reordered.status_code == 200
    moved = next(habit for habit in reordered.json() if habit["id"] == exercise["id"])
    assert moved["section_id"] == target["id"]
    assert moved["sort_order"] == 5

    bad_section = await client.post(
        "/api/habits/reorder",
        headers=trusted_headers,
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
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    water = (await _habits_by_name(client, trusted_headers))["Water"]
    valued = await client.put(
        f"/api/habits/{water['id']}/entries/2026-07-23",
        headers=trusted_headers,
        json={"numeric_value": "6"},
    )
    note_only = await client.put(
        f"/api/habits/{water['id']}/entries/2026-07-23",
        headers=trusted_headers,
        json={"note": "felt good"},
    )

    assert valued.status_code == 200
    assert note_only.status_code == 200
    assert note_only.json()["numeric_value"] == "6.0000"
    assert note_only.json()["note"] == "felt good"


async def test_patch_profile_rejects_unknown_timezone(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    rejected = await client.patch(
        "/api/profile", headers=trusted_headers, json={"timezone": "Mars/Phobos"}
    )
    unchanged = await client.get("/api/context", headers=trusted_headers)

    assert rejected.status_code == 400
    assert rejected.json()["code"] == "invalid_timezone"
    assert unchanged.json()["profile"]["timezone"] == "America/Chicago"


async def test_profile_timezone_drives_today(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    # Timestamps are stored in UTC; the configurable profile timezone is what
    # maps them to a calendar day. Changing it changes what "today" resolves to.
    from datetime import datetime
    from zoneinfo import ZoneInfo

    zone = "Pacific/Kiritimati"  # UTC+14, so its "today" can lead UTC's
    updated = await client.patch("/api/profile", headers=trusted_headers, json={"timezone": zone})
    assert updated.status_code == 200
    assert updated.json()["timezone"] == zone

    before = datetime.now(ZoneInfo(zone)).date().isoformat()
    context = await client.get("/api/context", headers=trusted_headers)
    after = datetime.now(ZoneInfo(zone)).date().isoformat()

    assert context.json()["profile"]["timezone"] == zone
    assert context.json()["today"] in {before, after}


async def test_patch_habit_and_section_update_fields(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    sections = (await client.get("/api/sections", headers=trusted_headers)).json()
    habits = await _habits_by_name(client, trusted_headers)

    section = await client.patch(
        f"/api/sections/{sections[0]['id']}",
        headers=trusted_headers,
        json={"name": "Renamed section", "collapsed": True},
    )
    habit = await client.patch(
        f"/api/habits/{habits['Meditate']['id']}",
        headers=trusted_headers,
        json={"name": "Meditation", "priority": False},
    )
    invalid_weekdays = await client.patch(
        f"/api/habits/{habits['Meditate']['id']}",
        headers=trusted_headers,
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


async def test_patch_non_select_habit_tolerates_empty_options_and_bands(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    # The web editor sends select_options: [] (and conditional_bands: []) on
    # every save. Patching a non-select habit with empty lists must succeed;
    # only a non-empty list on the wrong habit type is an error.
    habits = await _habits_by_name(client, trusted_headers)
    wake_up = habits["Wake up"]  # a time habit

    ok = await client.patch(
        f"/api/habits/{wake_up['id']}",
        headers=trusted_headers,
        json={"name": "Wake up early", "select_options": [], "conditional_bands": []},
    )
    rejected = await client.patch(
        f"/api/habits/{wake_up['id']}",
        headers=trusted_headers,
        json={"select_options": [{"label": "Nope", "color": "#123456"}]},
    )

    assert ok.status_code == 200
    assert ok.json()["name"] == "Wake up early"
    assert ok.json()["select_options"] == []
    assert rejected.status_code == 400
    assert rejected.json()["code"] == "invalid_options"


async def test_rest_clear_entry_removes_the_row(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    water = (await _habits_by_name(client, trusted_headers))["Water"]
    await client.put(
        f"/api/habits/{water['id']}/entries/2026-07-22",
        headers=trusted_headers,
        json={"numeric_value": "4"},
    )
    cleared = await client.delete(
        f"/api/habits/{water['id']}/entries/2026-07-22", headers=trusted_headers
    )
    entries = await client.get(
        "/api/entries?from=2026-07-22&to=2026-07-22", headers=trusted_headers
    )

    assert cleared.status_code == 204
    assert all(entry["habit_id"] != water["id"] for entry in entries.json()["entries"])


async def test_chart_create_patch_and_delete(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    created = await client.post(
        "/api/charts",
        headers=trusted_headers,
        json={"name": "Custom chart", "type": "line", "range_kind": "7d", "config": {}},
    )
    assert created.status_code == 201
    chart_id = created.json()["id"]

    patched = await client.patch(
        f"/api/charts/{chart_id}",
        headers=trusted_headers,
        json={"name": "Renamed chart", "range_kind": "90d"},
    )
    deleted = await client.delete(f"/api/charts/{chart_id}", headers=trusted_headers)
    missing = await client.patch(
        f"/api/charts/{chart_id}", headers=trusted_headers, json={"name": "Gone"}
    )

    assert patched.status_code == 200
    assert patched.json()["name"] == "Renamed chart"
    assert patched.json()["range_kind"] == "90d"
    assert deleted.status_code == 204
    assert missing.status_code == 404
    assert missing.json()["code"] == "chart_not_found"


async def test_list_entries_rejects_inverted_range(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    response = await client.get(
        "/api/entries?from=2026-07-27&to=2026-06-30", headers=trusted_headers
    )
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_date_range"


async def test_time_conditional_bands_must_increase(
    client: httpx.AsyncClient, trusted_headers: dict[str, str]
) -> None:
    section = (await client.get("/api/sections", headers=trusted_headers)).json()[0]
    descending = await client.post(
        "/api/habits",
        headers=trusted_headers,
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
        headers=trusted_headers,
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
        headers=trusted_headers,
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
    trusted_headers: dict[str, str],
    mcp_headers: dict[str, str],
    home_assistant_headers: dict[str, str],
) -> None:
    water = (await _habits_by_name(client, trusted_headers))["Water"]
    future = await _today(client, trusted_headers) + timedelta(days=5)

    rest = await client.put(
        f"/api/habits/{water['id']}/entries/{future.isoformat()}",
        headers=trusted_headers,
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
    trusted_headers: dict[str, str],
    home_assistant_headers: dict[str, str],
) -> None:
    water = (await _habits_by_name(client, trusted_headers))["Water"]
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
    trusted_headers: dict[str, str],
) -> None:
    water = (await _habits_by_name(client, trusted_headers))["Water"]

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
    trusted_headers: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    from tala_api import routes
    from tala_api.main import app

    def boom(_session: object) -> None:
        raise RuntimeError("boom secret internals")

    monkeypatch.setattr(routes, "get_profile", boom)
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as raw_client:
        response = await raw_client.get("/api/context", headers=trusted_headers)

    assert response.status_code == 500
    assert response.json()["code"] == "internal_error"
    assert "boom" not in response.text
