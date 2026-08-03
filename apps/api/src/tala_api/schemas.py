from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .time_values import TimeParseError, parse_time_input

HabitType = Literal["boolean", "numeric", "time", "select"]
ChartType = Literal["summary", "heatmap", "line", "span"]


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


class ProfilePatch(BaseModel):
    timezone: str | None = Field(default=None, min_length=1, max_length=100)
    week_start: Literal["saturday", "sunday", "monday"] | None = None
    time_format: Literal["12h", "24h"] | None = None
    theme: Literal["system", "light", "dark"] | None = None


class ContextRead(BaseModel):
    profile: ProfileRead
    today: date
    capabilities: list[str]


class ApiTokenCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)


class ApiTokenRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    token_prefix: str
    created_at: datetime


class ApiTokenCreated(ApiTokenRead):
    token: str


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


class SelectOptionWrite(BaseModel):
    id: uuid.UUID | None = None
    label: str = Field(min_length=1, max_length=80)
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    sort_order: int = 0


class SelectOptionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    label: str
    color: str
    sort_order: int


class ConditionalBandWrite(BaseModel):
    id: uuid.UUID | None = None
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    upper_numeric: Decimal | None = None
    upper_time: str | None = None
    sort_order: int = 0

    @model_validator(mode="after")
    def one_bound(self) -> ConditionalBandWrite:
        if self.upper_numeric is not None and self.upper_time is not None:
            raise ValueError("a conditional band can use a numeric or time bound, not both")
        return self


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
    type: HabitType
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    sort_order: int = 0
    active_weekdays: list[int] = Field(default_factory=lambda: list(range(7)))
    priority: bool = False
    show_streaks: bool = True
    streak_gradient: bool = True
    unit: str | None = Field(default=None, max_length=40)
    numeric_goal: Decimal | None = None
    time_goal: str | None = None
    goal_operator: str | None = None
    multi_select: bool = False
    conditional_styling_enabled: bool = False
    select_options: list[SelectOptionWrite] = Field(default_factory=list)
    conditional_bands: list[ConditionalBandWrite] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_configuration(self) -> HabitCreate:
        if not self.active_weekdays or any(day not in range(7) for day in self.active_weekdays):
            raise ValueError(
                "active_weekdays must contain values from 0 (Monday) through 6 (Sunday)"
            )
        self.active_weekdays = sorted(set(self.active_weekdays))
        if self.type == "select" and not self.select_options:
            raise ValueError("select habits require at least one option")
        if self.type != "select" and self.select_options:
            raise ValueError("only select habits can define options")
        if self.type == "numeric":
            if self.time_goal is not None or self.goal_operator not in {
                None,
                "at_least",
                "exactly",
                "at_most",
            }:
                raise ValueError("numeric habits require a numeric goal operator")
            if (self.numeric_goal is None) != (self.goal_operator is None):
                raise ValueError("numeric goals require both a value and operator")
        elif self.type == "time":
            if self.numeric_goal is not None or self.goal_operator not in {
                None,
                "before",
                "at",
                "after",
            }:
                raise ValueError("time habits require a time goal operator")
            if (self.time_goal is None) != (self.goal_operator is None):
                raise ValueError("time goals require both a time and operator")
        elif any(
            value is not None for value in (self.numeric_goal, self.time_goal, self.goal_operator)
        ):
            raise ValueError("Boolean and Select habits cannot define numeric or time goals")
        if self.type not in {"numeric", "time"} and self.conditional_bands:
            raise ValueError("conditional bands are only supported by numeric and time habits")
        if self.conditional_styling_enabled and not self.conditional_bands:
            raise ValueError("conditional styling requires at least one band")
        ordered = sorted(self.conditional_bands, key=lambda band: band.sort_order)
        for index, band in enumerate(ordered):
            final = index == len(ordered) - 1
            bound = band.upper_numeric if self.type == "numeric" else band.upper_time
            wrong_bound = band.upper_time if self.type == "numeric" else band.upper_numeric
            if (
                wrong_bound is not None
                or (final and bound is not None)
                or (not final and bound is None)
            ):
                raise ValueError(
                    "conditional bands require typed upper bounds and an unbounded final band"
                )
        numeric_bounds = [
            band.upper_numeric for band in ordered if band.upper_numeric is not None
        ]
        if numeric_bounds != sorted(set(numeric_bounds)):
            raise ValueError("numeric conditional band bounds must increase")
        time_bounds = []
        for band in ordered:
            if band.upper_time is None:
                continue
            try:
                time_bounds.append(parse_time_input(band.upper_time))
            except TimeParseError as error:
                raise ValueError(str(error)) from error
        if time_bounds != sorted(set(time_bounds)):
            raise ValueError("time conditional band bounds must increase")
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
    streak_gradient: bool | None = None
    unit: str | None = Field(default=None, max_length=40)
    numeric_goal: Decimal | None = None
    time_goal: str | None = None
    goal_operator: str | None = None
    multi_select: bool | None = None
    conditional_styling_enabled: bool | None = None
    select_options: list[SelectOptionWrite] | None = None
    conditional_bands: list[ConditionalBandWrite] | None = None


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
    selected_option_ids: list[uuid.UUID] | None = None
    note: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def one_payload(self) -> EntryWrite:
        count = sum(
            value is not None
            for value in (
                self.boolean_state,
                self.numeric_value,
                self.time_value,
                self.selected_option_ids,
            )
        )
        if count > 1:
            raise ValueError("only one typed entry value may be supplied")
        if count == 0 and self.note is None:
            raise ValueError("an entry value or note must be supplied")
        return self


class HomeAssistantEntryWrite(BaseModel):
    boolean_state: Literal["done", "skip"] | None = None
    numeric_value: Decimal | None = None
    time_value: str | None = None
    selected_option_ids: list[uuid.UUID] | None = None
    note: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def exactly_one_value(self) -> HomeAssistantEntryWrite:
        count = sum(
            value is not None
            for value in (
                self.boolean_state,
                self.numeric_value,
                self.time_value,
                self.selected_option_ids,
            )
        )
        if count != 1:
            raise ValueError("exactly one typed entry value must be supplied")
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


class DailyPointRead(BaseModel):
    date: date
    tracked: bool
    skipped: bool
    excluded: bool
    goal_met: bool | None
    numeric_value: Decimal | None = None
    time_value: str | None = None


class HabitStatsRead(BaseModel):
    habit_id: uuid.UUID
    name: str
    type: str
    unit: str | None
    tracking_current_streak: int
    tracking_best_streak: int
    goal_current_streak: int | None
    goal_best_streak: int | None
    tracked_days: int
    possible_days: int
    tracking_rate: int
    goal_days: int | None
    goal_possible_days: int | None
    goal_rate: int | None
    average: Decimal | None
    latest_value: str | None
    points: list[DailyPointRead]


class StatsRead(BaseModel):
    from_date: date
    to_date: date
    total_tracked: int
    total_possible: int
    tracking_rate: int
    total_goal_met: int
    total_goal_possible: int
    goal_rate: int
    perfect_days: int
    best_tracking_streak: int
    best_tracking_streak_habit: str | None
    habits: list[HabitStatsRead]


class HomeAssistantSnapshotRead(BaseModel):
    context: ContextRead
    habits: list[HabitRead]
    entries: list[EntryRead]
    stats_days: int
    stats: StatsRead


class ChartCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    type: ChartType
    range_kind: Literal["7d", "30d", "90d", "365d", "ytd", "custom"] = "30d"
    config: dict[str, Any] = Field(default_factory=dict)
    sort_order: int = 0


class ChartPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    type: ChartType | None = None
    range_kind: Literal["7d", "30d", "90d", "365d", "ytd", "custom"] | None = None
    config: dict[str, Any] | None = None
    sort_order: int | None = None


class ChartRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    type: str
    range_kind: str
    config: dict[str, Any]
    sort_order: int
    created_at: datetime
    updated_at: datetime


class ImportResult(BaseModel):
    imported_profiles: int
    imported_sections: int
    imported_habits: int
    imported_entries: int
    imported_charts: int
