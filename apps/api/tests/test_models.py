from __future__ import annotations

from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

from habit_ledger_api.models import Base


def test_schema_compiles_for_postgresql() -> None:
    dialect = postgresql.dialect()
    statements = [
        str(CreateTable(table).compile(dialect=dialect)) for table in Base.metadata.sorted_tables
    ]

    assert len(statements) == 8
    assert any("CREATE TABLE entries" in statement for statement in statements)
    assert all("JSON" in statement or "CREATE TABLE" in statement for statement in statements)
