from __future__ import annotations

import ipaddress
import logging
import math
import os
from collections import Counter
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    YamlConfigSettingsSource,
)

# Tala is configured entirely from a YAML file. A single environment variable,
# TALA_CONFIG, locates it (default: ./config.yaml relative to the working
# directory). Everything else — database, CORS, timezone, static assets, and the
# trusted-proxy / MCP auth surface — lives in that file.
CONFIG_ENV_VAR = "TALA_CONFIG"
DEFAULT_CONFIG_PATH = "config.yaml"

IpNetwork = ipaddress.IPv4Network | ipaddress.IPv6Network

logger = logging.getLogger("tala.config")


def config_path() -> Path:
    return Path(os.environ.get(CONFIG_ENV_VAR, DEFAULT_CONFIG_PATH))


class TrustedProxy(BaseModel):
    """A source network that Tala treats as an authenticated access proxy.

    A request is proxy-authenticated when its direct socket peer address falls
    inside one of ``networks``. Tala is reached only through an authenticating
    reverse proxy, so the socket peer is the whole trust boundary; the request
    Host is never consulted. Production names the proxy's exact address
    (for example 192.0.2.10/32).

    ``hosts`` is still accepted so existing configuration loads, but it is
    ignored: it once added a Host match that only broke aliases and ports.
    """

    networks: list[str] = Field(min_length=1)
    hosts: list[str] | None = None

    @field_validator("networks")
    @classmethod
    def _networks_parse(cls, networks: list[str]) -> list[str]:
        # Fail at startup, not on the first request. Errors name only the
        # index: a pasted value can carry something that must not reach logs.
        for index, network in enumerate(networks):
            if "%" in network:
                # A zone ID scopes a link-local address to one interface; the
                # socket peer is compared without one, so it can never match.
                raise ValueError(f"networks[{index}] must not carry a zone ID")
            try:
                ipaddress.ip_network(network, strict=False)
            except ValueError:
                raise ValueError(f"networks[{index}] is not an IP network") from None
        return networks

    @model_validator(mode="after")
    def _warn_ignored_hosts(self) -> TrustedProxy:
        if self.hosts is not None:
            logger.warning(
                "auth.trusted_proxies[].hosts is ignored: trust is the socket peer alone; "
                "remove the key"
            )
        return self

    def parsed_networks(self) -> list[IpNetwork]:
        return [ipaddress.ip_network(network, strict=False) for network in self.networks]


# The values shipped in config.example.yaml and deploy/ examples, and words that
# only appear in a placeholder someone forgot to replace.
PLACEHOLDER_TOKENS = frozenset(
    {
        "replace-with-a-separate-long-random-mcp-token",
        "replace-with-a-long-random-mcp-token",
    }
)
PLACEHOLDER_MARKERS = ("replace-with", "replace_with", "changeme", "change-me", "change_me",
                       "placeholder", "example", "your-token", "your_token")
MIN_MCP_TOKEN_BITS = 64


def token_entropy_bits(token: str) -> float:
    """Estimate a token's entropy from its own character distribution.

    A lower bound for random tokens and a cheap way to catch repeated or
    near-constant values such as "aaaaaaaaaaaaaaaa" or "0000111100001111".
    """
    counts = Counter(token)
    length = len(token)
    return -sum(count * math.log2(count / length) for count in counts.values())


class AuthSettings(BaseModel):
    # Never echo a configured token in a validation error.
    model_config = ConfigDict(hide_input_in_errors=True)

    # The MCP transport keeps a dedicated bearer token; it is never satisfied by
    # trusted-proxy authentication. Managed REST tokens live in the database.
    mcp_bearer_token: str = Field(min_length=16)
    trusted_proxies: list[TrustedProxy] = Field(default_factory=list)

    @field_validator("mcp_bearer_token")
    @classmethod
    def _mcp_token_is_secret(cls, token: str) -> str:
        # Fail at startup rather than serve /mcp behind a guessable token. The
        # messages never repeat the value.
        lowered = token.lower()
        if lowered in PLACEHOLDER_TOKENS or any(
            marker in lowered for marker in PLACEHOLDER_MARKERS
        ):
            raise ValueError(
                "auth.mcp_bearer_token is a placeholder; set a long random value "
                "(for example: python -c 'import secrets; print(secrets.token_urlsafe(32))')"
            )
        if token_entropy_bits(token) < MIN_MCP_TOKEN_BITS:
            raise ValueError(
                f"auth.mcp_bearer_token is too predictable (under {MIN_MCP_TOKEN_BITS} bits); "
                "set a long random value"
            )
        return token


class Settings(BaseSettings):
    # Validation errors reach container logs; never repeat a configured value.
    model_config = SettingsConfigDict(extra="ignore", hide_input_in_errors=True)

    database_url: str
    cors_origins: list[str]
    static_dir: str | None = None
    auth: AuthSettings

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # Values passed to the constructor win (tests build Settings directly);
        # otherwise everything is read from the YAML file located by TALA_CONFIG.
        return (
            init_settings,
            YamlConfigSettingsSource(settings_cls, yaml_file=config_path()),
        )


_override: Settings | None = None


@lru_cache
def _load_settings() -> Settings:
    return Settings()


def get_settings() -> Settings:
    if _override is not None:
        return _override
    return _load_settings()


def use_settings(settings: Settings | None) -> None:
    """Install an explicit Settings instance (tests) or clear the override."""
    global _override
    _override = settings
    _load_settings.cache_clear()
