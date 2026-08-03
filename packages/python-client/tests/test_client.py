from __future__ import annotations

import importlib.util

import httpx

from tala_api_client import AuthenticatedClient, Client
from tala_api_client.api.account import get_context
from tala_api_client.api.habits import list_habits
from tala_api_client.contract import OPENAPI_SHA256
from tala_api_client.models.context_read import ContextRead
from tala_api_client.models.habit_read import HabitRead


def test_authenticated_client_sends_bearer_token() -> None:
    # A managed API token is now first-class: AuthenticatedClient adds the bearer
    # header modeled by the HTTPBearer security scheme.
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer tala_test-token"
        assert request.url.path == "/api/context"
        return httpx.Response(
            200,
            json={
                "profile": {
                    "id": "43b54351-f8aa-5364-ae3f-2352338f29b0",
                    "timezone": "America/Chicago",
                    "week_start": "monday",
                    "time_format": "12h",
                    "theme": "light",
                },
                "today": "2026-07-29",
                "capabilities": ["boolean_entries", "stats"],
            },
        )

    client = AuthenticatedClient(
        base_url="https://tala.example.com",
        token="tala_test-token",
        httpx_args={"transport": httpx.MockTransport(handler)},
    )
    result = get_context.sync(client=client)

    assert isinstance(result, ContextRead)
    assert result.today.isoformat() == "2026-07-29"
    assert result.profile.timezone == "America/Chicago"


def test_generated_client_parses_habit_lists() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/habits"
        assert request.url.params["include_archived"] == "false"
        return httpx.Response(
            200,
            json=[
                {
                    "id": "4936f16d-fbb8-5060-9c1f-22ab254a3916",
                    "section_id": "d3df79ba-f5de-522f-9c12-f2138c653e83",
                    "name": "Water",
                    "description": None,
                    "type": "numeric",
                    "color": "#0d9488",
                    "sort_order": 1,
                    "active_weekdays": [0, 1, 2, 3, 4, 5, 6],
                    "priority": True,
                    "show_streaks": True,
                    "streak_gradient": True,
                    "unit": "glasses",
                    "numeric_goal": "8.0000",
                    "time_goal": None,
                    "goal_operator": "at_least",
                    "multi_select": False,
                    "conditional_styling_enabled": False,
                    "archived_at": None,
                    "select_options": [],
                    "conditional_bands": [],
                }
            ],
        )

    client = Client(
        base_url="https://tala.example.com",
        httpx_args={"transport": httpx.MockTransport(handler)},
    )
    result = list_habits.sync(client=client)

    assert isinstance(result, list)
    assert isinstance(result[0], HabitRead)
    assert result[0].name == "Water"


def test_contract_hash_is_embedded() -> None:
    assert len(OPENAPI_SHA256) == 64
    assert all(character in "0123456789abcdef" for character in OPENAPI_SHA256)


def test_openapi_sha256_matches_file_hash() -> None:
    import hashlib
    from pathlib import Path

    openapi_file = Path(__file__).parent.parent / "openapi.json"
    actual_hash = hashlib.sha256(openapi_file.read_bytes()).hexdigest()
    assert OPENAPI_SHA256 == actual_hash, (
        f"OPENAPI_SHA256 ({OPENAPI_SHA256}) does not match the actual file hash ({actual_hash}). "
        "Regenerate the Python client with check-python-client.sh."
    )


def test_mcp_transport_is_not_exposed_by_the_rest_client() -> None:
    assert importlib.util.find_spec("tala_api_client.api.mcp") is None
