from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import TalaApiClient, TalaApiError, TalaAuthenticationError
from .const import DEFAULT_SCAN_INTERVAL_SECONDS

_LOGGER = logging.getLogger(__name__)


class TalaDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinate one bulk Tala snapshot for all entities."""

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        client: TalaApiClient,
        stats_days: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name="Tala",
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL_SECONDS),
            always_update=False,
        )
        self.client = client
        self.stats_days = stats_days

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.client.async_get_snapshot(self.stats_days)
        except TalaAuthenticationError as error:
            raise ConfigEntryAuthFailed from error
        except TalaApiError as error:
            raise UpdateFailed(str(error)) from error

    async def async_set_entry(
        self,
        habit_id: str,
        local_date: str,
        payload: dict[str, Any],
    ) -> None:
        try:
            await self.client.async_set_entry(habit_id, local_date, payload)
        except TalaAuthenticationError as error:
            raise ConfigEntryAuthFailed from error
        except TalaApiError as error:
            raise UpdateFailed(str(error)) from error
        await self.async_request_refresh()

    async def async_clear_entry(self, habit_id: str, local_date: str) -> None:
        try:
            await self.client.async_clear_entry(habit_id, local_date)
        except TalaAuthenticationError as error:
            raise ConfigEntryAuthFailed from error
        except TalaApiError as error:
            raise UpdateFailed(str(error)) from error
        await self.async_request_refresh()

    def habit(self, habit_id: str) -> dict[str, Any] | None:
        return next((habit for habit in self.data["habits"] if habit["id"] == habit_id), None)
