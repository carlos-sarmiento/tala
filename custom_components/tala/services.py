from __future__ import annotations

from datetime import date, time
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr

from .const import (
    ATTR_DATE,
    ATTR_HABIT,
    ATTR_NOTE,
    ATTR_SELECTIONS,
    ATTR_VALUE,
    DOMAIN,
    SERVICE_CLEAR,
    SERVICE_MARK_DONE,
    SERVICE_NAMES,
    SERVICE_SET_NUMERIC,
    SERVICE_SET_SELECTION,
    SERVICE_SET_TIME,
    SERVICE_SKIP,
)


def _numeric_validator(value: int | float | str) -> str:
    """Validate that value is numeric and return its string representation."""
    if isinstance(value, str):
        try:
            float(value)
            return value
        except ValueError as e:
            raise vol.Invalid(f"Invalid numeric value: {value}") from e
    if isinstance(value, (int, float)):
        return repr(value)
    raise vol.Invalid(f"Expected numeric value, got {type(value).__name__}")


def _base_schema() -> dict[vol.Marker, Any]:
    return {
        vol.Required(ATTR_HABIT): cv.string,
        vol.Optional(ATTR_DATE): cv.date,
        vol.Optional(ATTR_NOTE): vol.All(cv.string, vol.Length(max=500)),
    }


def _resolve_habit(hass: HomeAssistant, device_id: str) -> tuple[Any, str, dict[str, Any]]:
    device = dr.async_get(hass).async_get(device_id)
    if device is None:
        raise ServiceValidationError("The selected Tala habit device does not exist")
    identifier = next(
        (identifier for identifier in device.identifiers if identifier[0] == DOMAIN),
        None,
    )
    if identifier is None or identifier[1].startswith("service_"):
        raise ServiceValidationError("Select a Tala habit device, not the Tala service device")
    config_entry = next(
        (
            hass.config_entries.async_get_entry(entry_id)
            for entry_id in device.config_entries
            if hass.config_entries.async_get_entry(entry_id) is not None
        ),
        None,
    )
    if config_entry is None or config_entry.domain != DOMAIN:
        raise ServiceValidationError("The selected Tala device is not configured")
    if (
        config_entry.state is not ConfigEntryState.LOADED
        or getattr(config_entry, "runtime_data", None) is None
    ):
        raise ServiceValidationError("Tala is not currently available")
    coordinator = config_entry.runtime_data.coordinator
    habit_id = identifier[1]
    habit = coordinator.habit(habit_id)
    if habit is None:
        raise ServiceValidationError("The selected Tala habit is unavailable or archived")
    return coordinator, habit_id, habit


def _local_date(call: ServiceCall, coordinator: Any) -> str:
    supplied = call.data.get(ATTR_DATE)
    if isinstance(supplied, date):
        return supplied.isoformat()
    return coordinator.data["context"]["today"]


def _with_note(call: ServiceCall, payload: dict[str, Any]) -> dict[str, Any]:
    if ATTR_NOTE in call.data:
        payload[ATTR_NOTE] = call.data[ATTR_NOTE]
    return payload


async def _handle_action(hass: HomeAssistant, call: ServiceCall) -> None:
    coordinator, habit_id, habit = _resolve_habit(hass, call.data[ATTR_HABIT])
    local_date = _local_date(call, coordinator)

    if call.service == SERVICE_CLEAR:
        await coordinator.async_clear_entry(habit_id, local_date)
        return
    if call.service == SERVICE_MARK_DONE:
        if habit["type"] != "boolean":
            raise ServiceValidationError("Mark done can only target a Boolean habit")
        payload = {"boolean_state": "done"}
    elif call.service == SERVICE_SET_NUMERIC:
        if habit["type"] != "numeric":
            raise ServiceValidationError("Set numeric can only target a Numeric habit")
        payload = {"numeric_value": call.data[ATTR_VALUE]}
    elif call.service == SERVICE_SET_TIME:
        if habit["type"] != "time":
            raise ServiceValidationError("Set time can only target a Time habit")
        value: time = call.data[ATTR_VALUE]
        payload = {"time_value": value.isoformat(timespec="minutes")}
    elif call.service == SERVICE_SET_SELECTION:
        if habit["type"] != "select":
            raise ServiceValidationError("Set selection can only target a Select habit")
        labels = call.data[ATTR_SELECTIONS]
        if not labels:
            raise ServiceValidationError("Provide at least one selection label")
        options = {option["label"].casefold(): option["id"] for option in habit["select_options"]}
        unknown = [label for label in labels if label.casefold() not in options]
        if unknown:
            raise ServiceValidationError(f"Unknown Tala selection: {', '.join(unknown)}")
        if not habit["multi_select"] and len(labels) > 1:
            raise ServiceValidationError("The selected Tala habit accepts only one option")
        payload = {"selected_option_ids": [options[label.casefold()] for label in labels]}
    elif call.service == SERVICE_SKIP:
        payload = {"boolean_state": "skip"}
    else:
        raise ServiceValidationError(f"Unknown Tala action: {call.service}")

    await coordinator.async_set_entry(habit_id, local_date, _with_note(call, payload))


async def async_setup_services(hass: HomeAssistant) -> None:
    async def handle_action(call: ServiceCall) -> None:
        await _handle_action(hass, call)

    schemas = {
        SERVICE_MARK_DONE: vol.Schema(_base_schema()),
        SERVICE_SET_NUMERIC: vol.Schema(
            {
                **_base_schema(),
                vol.Required(ATTR_VALUE): vol.All(vol.Any(int, float, str), _numeric_validator),
            }
        ),
        SERVICE_SET_TIME: vol.Schema({**_base_schema(), vol.Required(ATTR_VALUE): cv.time}),
        SERVICE_SET_SELECTION: vol.Schema(
            {**_base_schema(), vol.Required(ATTR_SELECTIONS): vol.All(cv.ensure_list, [cv.string])}
        ),
        SERVICE_SKIP: vol.Schema(_base_schema()),
        SERVICE_CLEAR: vol.Schema(
            {
                vol.Required(ATTR_HABIT): cv.string,
                vol.Optional(ATTR_DATE): cv.date,
            }
        ),
    }
    for service_name in SERVICE_NAMES:
        if hass.services.has_service(DOMAIN, service_name):
            continue
        hass.services.async_register(
            DOMAIN,
            service_name,
            handle_action,
            schema=schemas[service_name],
        )
