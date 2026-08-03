from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, time
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class Profile(TimestampMixin, Base):
    __tablename__ = "profiles"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    timezone: Mapped[str] = mapped_column(String(100))
    week_start: Mapped[str] = mapped_column(String(16))
    time_format: Mapped[str] = mapped_column(String(8))
    theme: Mapped[str] = mapped_column(String(16))


class ApiToken(Base):
    __tablename__ = "api_tokens"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    token_prefix: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Section(TimestampMixin, Base):
    __tablename__ = "sections"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120))
    sort_order: Mapped[int] = mapped_column(Integer)
    collapsed: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    habits: Mapped[list[Habit]] = relationship(back_populates="section")


class Habit(TimestampMixin, Base):
    __tablename__ = "habits"
    __table_args__ = (
        CheckConstraint("type IN ('boolean','numeric','time','select')", name="habit_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    section_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sections.id"))
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str | None] = mapped_column(Text)
    type: Mapped[str] = mapped_column(String(16))
    color: Mapped[str] = mapped_column(String(16))
    sort_order: Mapped[int] = mapped_column(Integer)
    active_weekdays: Mapped[list[int]] = mapped_column(JSON)
    priority: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    show_streaks: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    streak_gradient: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    unit: Mapped[str | None] = mapped_column(String(40))
    numeric_goal: Mapped[Decimal | None] = mapped_column(Numeric(14, 4))
    time_goal: Mapped[time | None] = mapped_column(Time)
    goal_operator: Mapped[str | None] = mapped_column(String(16))
    multi_select: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    conditional_styling_enabled: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0"
    )
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    section: Mapped[Section] = relationship(back_populates="habits")
    select_options: Mapped[list[SelectOption]] = relationship(
        back_populates="habit", cascade="all, delete-orphan", order_by="SelectOption.sort_order"
    )
    conditional_bands: Mapped[list[ConditionalBand]] = relationship(
        back_populates="habit", cascade="all, delete-orphan", order_by="ConditionalBand.sort_order"
    )
    entries: Mapped[list[Entry]] = relationship(
        back_populates="habit", cascade="all, delete-orphan"
    )


class SelectOption(Base):
    __tablename__ = "select_options"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    habit_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("habits.id", ondelete="CASCADE"))
    label: Mapped[str] = mapped_column(String(80))
    color: Mapped[str] = mapped_column(String(16))
    sort_order: Mapped[int] = mapped_column(Integer)
    habit: Mapped[Habit] = relationship(back_populates="select_options")


class ConditionalBand(Base):
    __tablename__ = "conditional_bands"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    habit_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("habits.id", ondelete="CASCADE"))
    color: Mapped[str] = mapped_column(String(16))
    upper_numeric: Mapped[Decimal | None] = mapped_column(Numeric(14, 4))
    upper_time: Mapped[time | None] = mapped_column(Time)
    sort_order: Mapped[int] = mapped_column(Integer)
    habit: Mapped[Habit] = relationship(back_populates="conditional_bands")


class Entry(TimestampMixin, Base):
    __tablename__ = "entries"
    __table_args__ = (
        UniqueConstraint("habit_id", "local_date", name="uq_entries_habit_date"),
        CheckConstraint(
            "boolean_state IS NULL OR boolean_state IN ('done','skip')", name="entry_state"
        ),
        CheckConstraint(
            "NOT (boolean_state IS NOT NULL AND numeric_value IS NOT NULL)",
            name="entry_boolean_numeric_exclusive",
        ),
        CheckConstraint(
            "NOT (boolean_state IS NOT NULL AND time_value IS NOT NULL)",
            name="entry_boolean_time_exclusive",
        ),
        CheckConstraint(
            "NOT (numeric_value IS NOT NULL AND time_value IS NOT NULL)",
            name="entry_numeric_time_exclusive",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    habit_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("habits.id", ondelete="CASCADE"))
    local_date: Mapped[date] = mapped_column(Date)
    boolean_state: Mapped[str | None] = mapped_column(String(8))
    numeric_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 4))
    time_value: Mapped[time | None] = mapped_column(Time)
    note: Mapped[str | None] = mapped_column(Text)
    habit: Mapped[Habit] = relationship(back_populates="entries")
    selected_options: Mapped[list[SelectOption]] = relationship(secondary="entry_select_options")


class EntrySelectOption(Base):
    __tablename__ = "entry_select_options"

    entry_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("entries.id", ondelete="CASCADE"), primary_key=True
    )
    option_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("select_options.id", ondelete="CASCADE"), primary_key=True
    )


class ChartConfig(TimestampMixin, Base):
    __tablename__ = "chart_configs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120))
    type: Mapped[str] = mapped_column(String(40))
    range_kind: Mapped[str] = mapped_column(String(40))
    config: Mapped[dict[str, Any]] = mapped_column(JSON)
    sort_order: Mapped[int] = mapped_column(Integer)
