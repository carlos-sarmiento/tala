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
    client = TalaApiClient(
        async_get_clientsession(hass),
        entry.data[CONF_URL],
        entry.data[CONF_TOKEN],
    )
    coordinator = TalaDataUpdateCoordinator(
        hass,
        entry,
        client,
        entry.data.get(CONF_STATS_DAYS, DEFAULT_STATS_DAYS),
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = TalaRuntimeData(client=client, coordinator=coordinator)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TalaConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
