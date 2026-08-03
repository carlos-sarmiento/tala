from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import quote

from aiohttp import ClientError, ClientResponse, ClientSession, ClientTimeout


class TalaApiError(Exception):
    """Base error returned by Tala or its transport."""


class TalaAuthenticationError(TalaApiError):
    """Raised when Tala rejects the API token."""


class TalaApiClient:
    """Small async client for Tala's Home Assistant API surface."""

    def __init__(self, session: ClientSession, base_url: str, token: str) -> None:
        self._session = session
        self.base_url = base_url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {token}"}

    async def async_get_snapshot(self, stats_days: int) -> dict[str, Any]:
        return await self._async_request(
            "GET", "/api/home-assistant/snapshot", params={"stats_days": stats_days}
        )

    async def async_set_entry(
        self,
        habit_id: str,
        local_date: str,
        payload: Mapping[str, Any],
    ) -> dict[str, Any]:
        return await self._async_request(
            "PATCH",
            self._entry_path(habit_id, local_date),
            json=dict(payload),
        )

    async def async_clear_entry(self, habit_id: str, local_date: str) -> None:
        await self._async_request("DELETE", self._entry_path(habit_id, local_date))

    def _entry_path(self, habit_id: str, local_date: str) -> str:
        return (
            "/api/home-assistant/habits/"
            f"{quote(habit_id, safe='')}/entries/{quote(local_date, safe='')}"
        )

    async def _async_request(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            async with self._session.request(
                method,
                f"{self.base_url}{path}",
                headers=self._headers,
                timeout=ClientTimeout(total=10),
                **kwargs,
            ) as response:
                return await self._async_handle_response(response)
        except ClientError as error:
            raise TalaApiError(f"Unable to communicate with Tala: {error}") from error

    async def _async_handle_response(self, response: ClientResponse) -> Any:
        if response.status in (401, 403):
            raise TalaAuthenticationError("Tala rejected the API token")
        if response.status >= 400:
            try:
                body = await response.json(content_type=None)
                detail = body.get("detail") or body.get("title")
            except (ClientError, ValueError, TypeError):
                detail = None
            raise TalaApiError(detail or f"Tala returned HTTP {response.status}")
        if response.status == 204:
            return None
        return await response.json(content_type=None)
