from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import TalaApiClient, TalaApiError, TalaAuthenticationError
from .const import CONF_STATS_DAYS, CONF_TOKEN, DEFAULT_STATS_DAYS, DOMAIN

_LOGGER = logging.getLogger(__name__)

_URL_SELECTOR = selector.TextSelector(
    selector.TextSelectorConfig(type=selector.TextSelectorType.URL)
)


def _normalize_url(value: str) -> str:
    """Validate and normalize a Tala base URL."""
    return cv.url(value).rstrip("/")


async def async_validate_input(
    hass: HomeAssistant, data: dict[str, Any]
) -> dict[str, str]:
    client = TalaApiClient(
        async_get_clientsession(hass), data[CONF_URL], data[CONF_TOKEN]
    )
    snapshot = await client.async_get_snapshot(data[CONF_STATS_DAYS])
    return {
        "title": "Tala",
        "unique_id": str(snapshot["context"]["profile"]["id"]),
    }


class TalaOptionsFlow(OptionsFlow):
    """Handle options for Tala."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            validation_input = {**self.config_entry.data, **user_input}
            try:
                validation_input[CONF_URL] = _normalize_url(validation_input[CONF_URL])
                await async_validate_input(self.hass, validation_input)
            except vol.Invalid:
                errors[CONF_URL] = "invalid_url"
            except TalaAuthenticationError:
                errors["base"] = "invalid_auth"
            except TalaApiError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error while updating Tala options")
                errors["base"] = "unknown"
            else:
                if CONF_URL in user_input:
                    user_input[CONF_URL] = validation_input[CONF_URL]
                return self.async_create_entry(title="", data=user_input)

        options = self.config_entry.options or {}
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_URL,
                        default=options.get(
                            CONF_URL, self.config_entry.data.get(CONF_URL, "")
                        ),
                    ): _URL_SELECTOR,
                    vol.Optional(
                        CONF_STATS_DAYS,
                        default=options.get(
                            CONF_STATS_DAYS,
                            self.config_entry.data.get(
                                CONF_STATS_DAYS, DEFAULT_STATS_DAYS
                            ),
                        ),
                    ): vol.All(vol.Coerce(int), vol.Range(min=7, max=365)),
                }
            ),
            errors=errors,
        )


class TalaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Configure Tala through the Home Assistant UI."""

    VERSION = 1
    _reauth_entry: ConfigEntry | None = None

    @staticmethod
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Create the options flow."""
        return TalaOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                user_input[CONF_URL] = _normalize_url(user_input[CONF_URL])
                info = await async_validate_input(self.hass, user_input)
            except vol.Invalid:
                errors[CONF_URL] = "invalid_url"
            except TalaAuthenticationError:
                errors["base"] = "invalid_auth"
            except TalaApiError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error while configuring Tala")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(info["unique_id"])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=info["title"], data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_URL): _URL_SELECTOR,
                    vol.Required(CONF_TOKEN): str,
                    vol.Required(CONF_STATS_DAYS, default=DEFAULT_STATS_DAYS): vol.All(
                        vol.Coerce(int), vol.Range(min=7, max=365)
                    ),
                }
            ),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        self._reauth_entry = self._get_reauth_entry()
        if self._reauth_entry is None:
            return self.async_abort(reason="reauth_failed")
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            if self._reauth_entry is None:
                return self.async_abort(reason="reauth_failed")
            updated = {**self._reauth_entry.data, CONF_TOKEN: user_input[CONF_TOKEN]}
            try:
                await async_validate_input(self.hass, updated)
            except TalaAuthenticationError:
                errors["base"] = "invalid_auth"
            except TalaApiError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error while reauthenticating Tala")
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(
                    self._reauth_entry,
                    data_updates={CONF_TOKEN: user_input[CONF_TOKEN]},
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_TOKEN): str}),
            errors=errors,
        )
