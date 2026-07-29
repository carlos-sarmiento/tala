from __future__ import annotations

import json
import logging
import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from pydantic import ValidationError
from sqlalchemy.orm import Session

from .analytics import get_stats
from .auth import require_mcp_access
from .database import get_session
from .errors import ApplicationError
from .schemas import ChartCreate, ChartRead, EntryWrite, HabitCreate, ProfileRead, SectionRead
from .serializers import entry_read, habit_read
from .services import (
    clear_entry,
    create_chart,
    create_habit,
    get_habit,
    get_profile,
    list_charts,
    list_entries,
    list_habits,
    list_sections,
    set_entry,
    today_for_profile,
)

logger = logging.getLogger("habit_ledger.mcp.audit")
# MCP remains an authenticated protocol transport, but it is deliberately not part of
# Tala's public REST/OpenAPI surface or generated API clients.
router = APIRouter(
    prefix="/mcp",
    dependencies=[Depends(require_mcp_access)],
    include_in_schema=False,
)
PROTOCOL_VERSION = "2025-06-18"


def tool(
    name: str, description: str, properties: dict[str, Any], required: list[str] | None = None
) -> dict[str, Any]:
    return {
        "name": name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": properties,
            "required": required or [],
            "additionalProperties": False,
        },
    }


TOOLS = [
    tool("get_account_context", "Read Tala's timezone, preferences, and today.", {}),
    tool("list_habits", "List active habits with types, goals, options, and colors.", {}),
    tool(
        "get_entries",
        "Read one habit's entries across an inclusive date range.",
        {
            "habit_id": {"type": "string", "format": "uuid"},
            "from": {"type": "string", "format": "date"},
            "to": {"type": "string", "format": "date"},
        },
        ["habit_id", "from", "to"],
    ),
    tool(
        "get_all_entries",
        "Read all entries across an inclusive date range.",
        {
            "from": {"type": "string", "format": "date"},
            "to": {"type": "string", "format": "date"},
        },
        ["from", "to"],
    ),
    tool(
        "get_stats",
        "Read tracking rates, goal rates, perfect days, streaks, averages, and daily points.",
        {
            "from": {"type": "string", "format": "date"},
            "to": {"type": "string", "format": "date"},
        },
        ["from", "to"],
    ),
    tool(
        "log_entry",
        "Create or replace one daily entry. Supply exactly one typed value, or a note.",
        {
            "habit_id": {"type": "string", "format": "uuid"},
            "date": {"type": "string", "format": "date"},
            "boolean_state": {"type": "string", "enum": ["done", "skip"]},
            "numeric_value": {"type": "number"},
            "time_value": {"type": "string"},
            "selected_option_ids": {
                "type": "array",
                "items": {"type": "string", "format": "uuid"},
            },
            "note": {"type": ["string", "null"], "maxLength": 500},
        },
        ["habit_id", "date"],
    ),
    tool(
        "clear_entry",
        "Remove one daily entry.",
        {
            "habit_id": {"type": "string", "format": "uuid"},
            "date": {"type": "string", "format": "date"},
        },
        ["habit_id", "date"],
    ),
    tool("list_sections", "List habit sections in display order.", {}),
    {
        "name": "create_habit",
        "description": "Create a new habit. This is additive and never edits existing habits.",
        "inputSchema": HabitCreate.model_json_schema(),
    },
    tool("list_charts", "List the saved Dashboard charts.", {}),
    {
        "name": "create_chart",
        "description": "Create a saved Dashboard chart.",
        "inputSchema": ChartCreate.model_json_schema(),
    },
]


def json_result(value: Any) -> dict[str, Any]:
    structured = jsonable_encoder(value)
    return {
        "content": [{"type": "text", "text": json.dumps(structured, ensure_ascii=False)}],
        "structuredContent": structured,
    }


def parse_range(arguments: dict[str, Any]) -> tuple[date, date]:
    return date.fromisoformat(arguments["from"]), date.fromisoformat(arguments["to"])


def execute_tool(session: Session, name: str, arguments: dict[str, Any]) -> Any:
    if name == "get_account_context":
        profile = get_profile(session)
        return {
            "profile": ProfileRead.model_validate(profile),
            "today": today_for_profile(profile),
        }
    if name == "list_habits":
        return [habit_read(habit) for habit in list_habits(session)]
    if name == "get_entries":
        habit_id = uuid.UUID(arguments["habit_id"])
        get_habit(session, habit_id)
        from_date, to_date = parse_range(arguments)
        return [
            entry_read(entry)
            for entry in list_entries(session, from_date, to_date)
            if entry.habit_id == habit_id
        ]
    if name == "get_all_entries":
        from_date, to_date = parse_range(arguments)
        return [entry_read(entry) for entry in list_entries(session, from_date, to_date)]
    if name == "get_stats":
        from_date, to_date = parse_range(arguments)
        return get_stats(session, from_date, to_date)
    if name == "log_entry":
        habit_id = uuid.UUID(arguments.pop("habit_id"))
        local_date = date.fromisoformat(arguments.pop("date"))
        entry_payload = EntryWrite.model_validate(arguments)
        entry_result = entry_read(set_entry(session, habit_id, local_date, entry_payload))
        logger.info("mcp_write tool=log_entry habit_id=%s date=%s", habit_id, local_date)
        return entry_result
    if name == "clear_entry":
        habit_id = uuid.UUID(arguments["habit_id"])
        local_date = date.fromisoformat(arguments["date"])
        clear_entry(session, habit_id, local_date)
        logger.info("mcp_write tool=clear_entry habit_id=%s date=%s", habit_id, local_date)
        return {"cleared": True, "habit_id": habit_id, "date": local_date}
    if name == "list_sections":
        return [SectionRead.model_validate(section) for section in list_sections(session)]
    if name == "create_habit":
        habit_payload = HabitCreate.model_validate(arguments)
        habit_result = habit_read(create_habit(session, habit_payload))
        logger.info("mcp_write tool=create_habit habit_id=%s", habit_result.id)
        return habit_result
    if name == "list_charts":
        return [ChartRead.model_validate(chart) for chart in list_charts(session)]
    if name == "create_chart":
        chart_payload = ChartCreate.model_validate(arguments)
        chart_result = ChartRead.model_validate(create_chart(session, chart_payload))
        logger.info("mcp_write tool=create_chart chart_id=%s", chart_result.id)
        return chart_result
    raise ApplicationError("Unknown MCP tool", "unknown_tool", 404)


@router.get("")
def mcp_capabilities() -> dict[str, Any]:
    return {
        "name": "tala",
        "transport": "streamable-http",
        "protocolVersion": PROTOCOL_VERSION,
        "status": "ready",
        "tools": [item["name"] for item in TOOLS],
    }


@router.post("")
def mcp_request(message: dict[str, Any], session: Session = Depends(get_session)) -> dict[str, Any]:
    request_id = message.get("id")
    method = message.get("method")
    try:
        if method == "initialize":
            result: Any = {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "tala", "version": "1.0.0"},
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            params = message.get("params") or {}
            name = params.get("name")
            arguments = dict(params.get("arguments") or {})
            if not isinstance(name, str):
                raise ApplicationError("Tool name is required", "invalid_tool_call")
            result = json_result(execute_tool(session, name, arguments))
        elif isinstance(method, str) and method.startswith("notifications/"):
            result = {}
        else:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {"code": -32601, "message": "Method not found"},
            }
        return {"jsonrpc": "2.0", "id": request_id, "result": result}
    except (ApplicationError, ValidationError, ValueError, KeyError) as error:
        logger.info("mcp_error method=%s request_id=%s error=%s", method, request_id, error)
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32602, "message": str(error)},
        }
