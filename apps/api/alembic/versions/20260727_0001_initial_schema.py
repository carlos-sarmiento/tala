"""Create the initial Habit Ledger schema and deterministic fixtures.

Revision ID: 20260727_0001
Revises:
Create Date: 2026-07-27 00:00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.orm import Session

from alembic import op
from habit_ledger_api.seed import DEFAULT_BASE_DATE, seed_database

revision: str = "20260727_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def timestamps() -> list[sa.Column[object]]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("timezone", sa.String(length=100), nullable=False),
        sa.Column("week_start", sa.String(length=16), nullable=False),
        sa.Column("time_format", sa.String(length=8), nullable=False),
        sa.Column("theme", sa.String(length=16), nullable=False),
        *timestamps(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "sections",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("collapsed", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        *timestamps(),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "habits",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("section_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("type", sa.String(length=16), nullable=False),
        sa.Column("color", sa.String(length=16), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("active_weekdays", sa.JSON(), nullable=False),
        sa.Column("priority", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("show_streaks", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("streak_gradient", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("unit", sa.String(length=40), nullable=True),
        sa.Column("numeric_goal", sa.Numeric(14, 4), nullable=True),
        sa.Column("time_goal", sa.Time(), nullable=True),
        sa.Column("goal_operator", sa.String(length=16), nullable=True),
        sa.Column("multi_select", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column(
            "conditional_styling_enabled", sa.Boolean(), server_default=sa.false(), nullable=False
        ),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        *timestamps(),
        sa.CheckConstraint("type IN ('boolean','numeric','time','select')", name="habit_type"),
        sa.ForeignKeyConstraint(["section_id"], ["sections.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "select_options",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("habit_id", sa.Uuid(), nullable=False),
        sa.Column("label", sa.String(length=80), nullable=False),
        sa.Column("color", sa.String(length=16), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["habit_id"], ["habits.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "conditional_bands",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("habit_id", sa.Uuid(), nullable=False),
        sa.Column("color", sa.String(length=16), nullable=False),
        sa.Column("upper_numeric", sa.Numeric(14, 4), nullable=True),
        sa.Column("upper_time", sa.Time(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["habit_id"], ["habits.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("habit_id", sa.Uuid(), nullable=False),
        sa.Column("local_date", sa.Date(), nullable=False),
        sa.Column("boolean_state", sa.String(length=8), nullable=True),
        sa.Column("numeric_value", sa.Numeric(14, 4), nullable=True),
        sa.Column("time_value", sa.Time(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        *timestamps(),
        sa.CheckConstraint(
            "boolean_state IS NULL OR boolean_state IN ('done','skip')", name="entry_state"
        ),
        sa.CheckConstraint(
            "NOT (boolean_state IS NOT NULL AND numeric_value IS NOT NULL)",
            name="entry_boolean_numeric_exclusive",
        ),
        sa.CheckConstraint(
            "NOT (boolean_state IS NOT NULL AND time_value IS NOT NULL)",
            name="entry_boolean_time_exclusive",
        ),
        sa.CheckConstraint(
            "NOT (numeric_value IS NOT NULL AND time_value IS NOT NULL)",
            name="entry_numeric_time_exclusive",
        ),
        sa.ForeignKeyConstraint(["habit_id"], ["habits.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("habit_id", "local_date", name="uq_entries_habit_date"),
    )
    op.create_table(
        "entry_select_options",
        sa.Column("entry_id", sa.Uuid(), nullable=False),
        sa.Column("option_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["entry_id"], ["entries.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["option_id"], ["select_options.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("entry_id", "option_id"),
    )
    op.create_table(
        "chart_configs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("type", sa.String(length=40), nullable=False),
        sa.Column("range_kind", sa.String(length=40), nullable=False),
        sa.Column("config", sa.JSON(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        *timestamps(),
        sa.PrimaryKeyConstraint("id"),
    )

    with Session(bind=op.get_bind(), expire_on_commit=False) as session:
        seed_database(session, DEFAULT_BASE_DATE)


def downgrade() -> None:
    op.drop_table("chart_configs")
    op.drop_table("entry_select_options")
    op.drop_table("entries")
    op.drop_table("conditional_bands")
    op.drop_table("select_options")
    op.drop_table("habits")
    op.drop_table("sections")
    op.drop_table("profiles")
