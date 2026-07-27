from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends

from .auth import require_mcp_access

logger = logging.getLogger("habit_ledger.mcp.audit")
router = APIRouter(prefix="/mcp", dependencies=[Depends(require_mcp_access)])


@router.get("")
def mcp_capabilities() -> dict[str, Any]:
    return {
        "name": "tala",
        "transport": "streamable-http",
        "status": "scaffold",
        "tools": [],
    }


@router.post("")
def mcp_request(message: dict[str, Any]) -> dict[str, Any]:
    request_id = message.get("id")
    logger.info("mcp_request_rejected method=%s request_id=%s", message.get("method"), request_id)
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {
            "code": -32601,
            "message": "MCP tools are not implemented in this logging milestone",
        },
    }
