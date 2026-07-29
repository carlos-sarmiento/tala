from __future__ import annotations

from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from alembic import command
from habit_ledger_api.config import get_settings

API_ROOT = Path(__file__).resolve().parents[1]


def alembic_config() -> Config:
    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(API_ROOT / "alembic"))
    return config


def test_clean_sqlite_upgrade_downgrade_upgrade(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database = tmp_path / "migration-round-trip.db"
    monkeypatch.setenv("HABIT_LEDGER_DATABASE_URL", f"sqlite:///{database}")
    get_settings.cache_clear()
    try:
        config = alembic_config()
        command.upgrade(config, "head")
        engine = create_engine(f"sqlite:///{database}")
        assert {"profiles", "habits", "entries", "chart_configs"}.issubset(
            inspect(engine).get_table_names()
        )
        command.downgrade(config, "base")
        assert inspect(engine).get_table_names() == ["alembic_version"]
        command.upgrade(config, "head")
        assert {"profiles", "habits", "entries", "chart_configs"}.issubset(
            inspect(engine).get_table_names()
        )
        engine.dispose()
    finally:
        get_settings.cache_clear()
