"""Backfill effective habit start dates and default dashboard charts.

Revision ID: 20260727_0002
Revises: 20260727_0001
Create Date: 2026-07-27 21:30:00
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa

from alembic import op

revision: str = "20260727_0002"
down_revision: str | None = "20260727_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NAMESPACE = uuid.UUID("8614c04e-48b9-4f47-a10c-c6787ce7e509")


def stable_id(kind: str, name: str) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, f"{kind}:{name}")


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            """
            UPDATE habits
            SET created_at = (
                SELECT MIN(entries.local_date) FROM entries WHERE entries.habit_id = habits.id
            )
            WHERE EXISTS (SELECT 1 FROM entries WHERE entries.habit_id = habits.id)
            """
        )
    )
    charts = sa.table(
        "chart_configs",
        sa.column("id", sa.Uuid()),
        sa.column("name", sa.String()),
        sa.column("type", sa.String()),
        sa.column("range_kind", sa.String()),
        sa.column("config", sa.JSON()),
        sa.column("sort_order", sa.Integer()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    habits = dict(bind.execute(sa.text("SELECT name, id FROM habits")).all())
    existing = bind.execute(sa.text("SELECT COUNT(*) FROM chart_configs")).scalar_one()
    if existing or not {"Steps", "Meditate", "Wind down", "Wake up"}.issubset(habits):
        return
    now = datetime.now(UTC)
    op.bulk_insert(
        charts,
        [
            {
                "id": stable_id("chart", "steps-trend"),
                "name": "Steps trend",
                "type": "line",
                "range_kind": "30d",
                "config": {"habit_ids": [str(habits["Steps"])]},
                "sort_order": 0,
                "created_at": now,
                "updated_at": now,
            },
            {
                "id": stable_id("chart", "meditation-heatmap"),
                "name": "Meditation consistency",
                "type": "heatmap",
                "range_kind": "90d",
                "config": {"habit_ids": [str(habits["Meditate"])]},
                "sort_order": 1,
                "created_at": now,
                "updated_at": now,
            },
            {
                "id": stable_id("chart", "sleep-span"),
                "name": "Sleep window",
                "type": "span",
                "range_kind": "30d",
                "config": {
                    "habit_ids": [str(habits["Wind down"]), str(habits["Wake up"])]
                },
                "sort_order": 2,
                "created_at": now,
                "updated_at": now,
            },
        ],
    )


def downgrade() -> None:
    ids = [
        stable_id("chart", "steps-trend"),
        stable_id("chart", "meditation-heatmap"),
        stable_id("chart", "sleep-span"),
    ]
    op.execute(
        sa.text("DELETE FROM chart_configs WHERE id IN (:first, :second, :third)").bindparams(
            first=ids[0], second=ids[1], third=ids[2]
        )
    )
