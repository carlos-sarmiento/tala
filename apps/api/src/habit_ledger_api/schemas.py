from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProblemDetail(BaseModel):
    type: str = "about:blank"
    title: str
    status: int
    detail: str
    code: str


class ProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    timezone: str
    week_start: str
    time_format: str
    theme: str


class ContextRead(BaseModel):
    profile: ProfileRead
    today: date
    capabilities: list[str]


class SectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    sort_order: int = 0


class SectionPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    sort_order: int | None = None
    collapsed: bool | None = None


class SectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    sort_order: int
    collapsed: bool
    archived_at: datetime | None


class SelectOptionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    label: str
    color: str
    sort_order: int


class ConditionalBandRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    color: str
    upper_numeric: Decimal | None
    upper_time: str | None
    sort_order: int


class HabitCreate(BaseModel):
    section_id: uuid.UUID
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None
    type: Literal["boolean", "numeric", "time", "select"]
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    sort_order: int = 0
    active_weekdays: list[int] = Field(default_factory=lambda: list(range(7)))
    priority: bool = False
    show_streaks: bool = True
    streak_gradient: bool = True
    unit: str | None = None
    numeric_goal: Decimal | None = None
    time_goal: str | None = None
    goal_operator: str | None = None
    multi_select: bool = False
    conditional_styling_enabled: bool = False

    @model_validator(mode="after")
    def validate_weekdays(self) -> HabitCreate:
        if not self.active_weekdays or any(day not in range(7) for day in self.active_weekdays):
            raise ValueError(
                "active_weekdays must contain values from 0 (Monday) through 6 (Sunday)"
            )
        self.active_weekdays = sorted(set(self.active_weekdays))
        return self


class HabitPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = None
    color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    section_id: uuid.UUID | None = None
    sort_order: int | None = None
    active_weekdays: list[int] | None = None
    priority: bool | None = None
    show_streaks: bool | None = None
    unit: str | None = None
    numeric_goal: Decimal | None = None
    time_goal: str | None = None
    goal_operator: str | None = None


class HabitRead(BaseModel):
    id: uuid.UUID
    section_id: uuid.UUID
    name: str
    description: str | None
    type: str
    color: str
    sort_order: int
    active_weekdays: list[int]
    priority: bool
    show_streaks: bool
    streak_gradient: bool
    unit: str | None
    numeric_goal: Decimal | None
    time_goal: str | None
    goal_operator: str | None
    multi_select: bool
    conditional_styling_enabled: bool
    archived_at: datetime | None
    select_options: list[SelectOptionRead]
    conditional_bands: list[ConditionalBandRead]


class HabitReorderItem(BaseModel):
    id: uuid.UUID
    section_id: uuid.UUID
    sort_order: int


class HabitReorder(BaseModel):
    habits: list[HabitReorderItem]


class EntryWrite(BaseModel):
    boolean_state: Literal["done", "skip"] | None = None
    numeric_value: Decimal | None = None
    time_value: str | None = None
    note: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def one_payload(self) -> EntryWrite:
        count = sum(
            value is not None for value in (self.boolean_state, self.numeric_value, self.time_value)
        )
        if count != 1:
            raise ValueError("exactly one entry value must be supplied")
        return self


class EntryRead(BaseModel):
    id: uuid.UUID
    habit_id: uuid.UUID
    local_date: date
    boolean_state: str | None
    numeric_value: Decimal | None
    time_value: str | None
    note: str | None
    selected_option_ids: list[uuid.UUID]
    created_at: datetime
    updated_at: datetime


class EntriesRead(BaseModel):
    from_date: date
    to_date: date
    entries: list[EntryRead]
