from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import voluptuous_serialize
from custom_components.tala.config_flow import TalaConfigFlow, TalaOptionsFlow
from homeassistant.helpers import config_validation as cv


def _serialize_form(result: dict) -> list[dict]:
    return voluptuous_serialize.convert(
        result["data_schema"], custom_serializer=cv.custom_serializer
    )


def _field(fields: list[dict], name: str) -> dict:
    return next(field for field in fields if field["name"] == name)


def _options_flow() -> TalaOptionsFlow:
    entry = SimpleNamespace(
        data={
            "url": "https://tala.example.test",
            "token": "secret",
            "stats_days": 30,
        },
        options={},
    )
    flow = TalaConfigFlow.async_get_options_flow(entry)
    flow.hass = SimpleNamespace(
        config_entries=SimpleNamespace(async_get_known_entry=lambda entry_id: entry)
    )
    flow.handler = "entry-id"
    return flow


def test_user_form_url_selector_is_serializable() -> None:
    result = asyncio.run(TalaConfigFlow().async_step_user())

    url_field = _field(_serialize_form(result), "url")

    assert url_field["selector"]["text"]["type"] == "url"


def test_options_form_url_selector_is_serializable() -> None:
    result = asyncio.run(_options_flow().async_step_init())

    url_field = _field(_serialize_form(result), "url")

    assert url_field["selector"]["text"]["type"] == "url"


def test_user_step_rejects_invalid_url_before_connecting() -> None:
    flow = TalaConfigFlow()
    flow.hass = SimpleNamespace()

    with patch(
        "custom_components.tala.config_flow.async_validate_input", new_callable=AsyncMock
    ) as validate_input:
        result = asyncio.run(
            flow.async_step_user({"url": "not a URL", "token": "secret", "stats_days": 30})
        )

    assert result["errors"] == {"url": "invalid_url"}
    validate_input.assert_not_awaited()


def test_options_step_rejects_invalid_url_before_connecting() -> None:
    flow = _options_flow()

    with patch(
        "custom_components.tala.config_flow.async_validate_input", new_callable=AsyncMock
    ) as validate_input:
        result = asyncio.run(flow.async_step_init({"url": "not a URL", "stats_days": 30}))

    assert result["errors"] == {"url": "invalid_url"}
    validate_input.assert_not_awaited()
