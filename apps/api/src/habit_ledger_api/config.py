from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="HABIT_LEDGER_",
        env_file=("../../.env", ".env"),
        extra="ignore",
    )

    database_url: str
    disable_auth: bool = False
    web_access_token: str = Field(min_length=16)
    mcp_bearer_token: str = Field(min_length=16)
    home_assistant_bearer_token: str = Field(min_length=16)
    cors_origins: list[str]
    profile_timezone: str


@lru_cache
def get_settings() -> Settings:
    return Settings()
