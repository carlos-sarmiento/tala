from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_URL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import TalaApiClient
from .const import CONF_STATS_DAYS, CONF_TOKEN, DEFAULT_STATS_DAYS
from .coordinator import TalaDataUpdateCoordinator
from .services import async_setup_services

PLATFORMS = [Platform.SENSOR]


@dataclass
class TalaRuntimeData:
    client: TalaApiClient
    coordinator: TalaDataUpdateCoordinator


type TalaConfigEntry = ConfigEntry[TalaRuntimeData]


async def async_setup(hass: HomeAssistant, _config: dict) -> bool:
    await async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: TalaConfigEntry) -> bool:
    _setup_runtime_data(hass, entry)
    await entry.runtime_data.coordinator.async_config_entry_first_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_update_listener))
    return True


def _setup_runtime_data(hass: HomeAssistant, entry: TalaConfigEntry) -> None:
    """Set up the runtime data for a config entry."""
    options = entry.options or {}
    url = options.get(CONF_URL) or entry.data[CONF_URL]
    stats_days = options.get(CONF_STATS_DAYS) or entry.data.get(CONF_STATS_DAYS, DEFAULT_STATS_DAYS)
    client = TalaApiClient(
        async_get_clientsession(hass),
        url,
        entry.data[CONF_TOKEN],
    )
    coordinator = TalaDataUpdateCoordinator(
        hass,
        entry,
        client,
        stats_days,
    )
    entry.runtime_data = TalaRuntimeData(client=client, coordinator=coordinator)


async def async_update_listener(hass: HomeAssistant, entry: TalaConfigEntry) -> None:
    """Handle options update."""
    _setup_runtime_data(hass, entry)
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: TalaConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
