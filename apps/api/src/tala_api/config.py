from __future__ import annotations

import ipaddress
import os
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field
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


def config_path() -> Path:
    return Path(os.environ.get(CONFIG_ENV_VAR, DEFAULT_CONFIG_PATH))


class TrustedProxy(BaseModel):
    """A network + Host pairing that Tala treats as an authenticated access proxy.

    A request is proxy-authenticated when its direct socket peer address falls
    inside one of ``networks`` AND the request's Host header matches one of
    ``hosts``. Both conditions must hold for the same entry.
    """

    networks: list[str] = Field(min_length=1)
    hosts: list[str] = Field(min_length=1)

    def parsed_networks(self) -> list[IpNetwork]:
        return [ipaddress.ip_network(network, strict=False) for network in self.networks]


class AuthSettings(BaseModel):
    # The MCP transport keeps a dedicated bearer token; it is never satisfied by
    # trusted-proxy authentication. Managed REST tokens live in the database.
    mcp_bearer_token: str = Field(min_length=16)
    trusted_proxies: list[TrustedProxy] = Field(default_factory=list)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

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
