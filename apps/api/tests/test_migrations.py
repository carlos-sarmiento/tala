from __future__ import annotations

from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text

from alembic import command
from tala_api.config import get_settings

API_ROOT = Path(__file__).resolve().parents[1]

EXPECTED_TABLES = {
    "profiles",
    "api_tokens",
    "sections",
    "habits",
    "entries",
    "chart_configs",
}


def alembic_config() -> Config:
    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(API_ROOT / "alembic"))
    return config


def test_migration_history_is_a_single_baseline() -> None:
    revisions = list(ScriptDirectory.from_config(alembic_config()).walk_revisions())
    assert len(revisions) == 1
    assert revisions[0].down_revision is None


def test_clean_sqlite_upgrade_downgrade_upgrade(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database = tmp_path / "migration-round-trip.db"
    monkeypatch.setenv("TALA_DATABASE_URL", f"sqlite:///{database}")
    get_settings.cache_clear()
    try:
        config = alembic_config()
        command.upgrade(config, "head")
        engine = create_engine(f"sqlite:///{database}")
        assert EXPECTED_TABLES.issubset(inspect(engine).get_table_names())
        # The baseline seeds exactly the one profile the app requires and nothing else.
        with engine.connect() as connection:
            assert connection.execute(text("SELECT COUNT(*) FROM profiles")).scalar_one() == 1
            assert connection.execute(text("SELECT COUNT(*) FROM habits")).scalar_one() == 0

        command.downgrade(config, "base")
        assert inspect(engine).get_table_names() == ["alembic_version"]

        command.upgrade(config, "head")
        assert EXPECTED_TABLES.issubset(inspect(engine).get_table_names())
        with engine.connect() as connection:
            assert connection.execute(text("SELECT COUNT(*) FROM profiles")).scalar_one() == 1
        engine.dispose()
    finally:
        get_settings.cache_clear()
