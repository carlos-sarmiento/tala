from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from .errors import ApplicationError
from .models import ChartConfig, ConditionalBand, Entry, Habit, Profile, Section, SelectOption
from .schemas import (
    ChartCreate,
    ChartPatch,
    ConditionalBandWrite,
    EntryWrite,
    HabitCreate,
    HabitPatch,
    HabitReorder,
    HomeAssistantEntryWrite,
    ProfilePatch,
    SectionCreate,
    SectionPatch,
    SelectOptionWrite,
)
from .time_values import TimeParseError, parse_time_input


def get_profile(session: Session) -> Profile:
    profile = session.scalar(select(Profile).limit(1))
    if profile is None:
        raise ApplicationError(
            "The profile has not been initialized", "profile_not_initialized", 503
        )
    return profile


def today_for_profile(profile: Profile) -> date:
    return datetime.now(ZoneInfo(profile.timezone)).date()


def patch_profile(session: Session, payload: ProfilePatch) -> Profile:
    profile = get_profile(session)
    if payload.timezone is not None:
        try:
            ZoneInfo(payload.timezone)
        except Exception as error:
            raise ApplicationError("Unknown timezone", "invalid_timezone") from error
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    session.commit()
    session.refresh(profile)
    return profile


def list_sections(session: Session) -> list[Section]:
    return list(
        session.scalars(select(Section).order_by(Section.sort_order, Section.name))
    )


def create_section(session: Session, payload: SectionCreate) -> Section:
    section = Section(**payload.model_dump())
    session.add(section)
    session.commit()
    session.refresh(section)
    return section


def patch_section(session: Session, section_id: uuid.UUID, payload: SectionPatch) -> Section:
    section = session.get(Section, section_id)
    if section is None:
        raise ApplicationError("Section not found", "section_not_found", 404)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(section, field, value)
    session.commit()
    session.refresh(section)
    return section


HABIT_LOAD = (
    selectinload(Habit.select_options),
    selectinload(Habit.conditional_bands),
)


def list_habits(session: Session, include_archived: bool = False) -> list[Habit]:
    statement = (
        select(Habit)
        .join(Section, Habit.section_id == Section.id)
        .options(*HABIT_LOAD)
        .order_by(Section.sort_order, Habit.sort_order, Habit.name)
    )
    if not include_archived:
        statement = statement.where(Habit.archived_at.is_(None))
    return list(session.scalars(statement))


def get_habit(session: Session, habit_id: uuid.UUID) -> Habit:
    habit = session.scalar(select(Habit).where(Habit.id == habit_id).options(*HABIT_LOAD))
    if habit is None:
        raise ApplicationError("Habit not found", "habit_not_found", 404)
    return habit


def create_habit(session: Session, payload: HabitCreate) -> Habit:
    if session.get(Section, payload.section_id) is None:
        raise ApplicationError("Section not found", "section_not_found", 404)
    values = payload.model_dump(exclude={"time_goal", "select_options", "conditional_bands"})
    if payload.time_goal is not None:
        try:
            values["time_goal"] = parse_time_input(payload.time_goal)
        except TimeParseError as error:
            raise ApplicationError(str(error), "invalid_time") from error
    habit = Habit(**values)
    habit.select_options = build_select_options(payload.select_options)
    habit.conditional_bands = build_conditional_bands(payload.conditional_bands)
    session.add(habit)
    session.commit()
    return get_habit(session, habit.id)


def patch_habit(session: Session, habit_id: uuid.UUID, payload: HabitPatch) -> Habit:
    habit = get_habit(session, habit_id)
    values = payload.model_dump(
        exclude_unset=True,
        exclude={"time_goal", "select_options", "conditional_bands"},
    )
    if "active_weekdays" in values:
        weekdays = values["active_weekdays"]
        if not weekdays or any(day not in range(7) for day in weekdays):
            raise ApplicationError("Invalid active weekdays", "invalid_weekdays")
        values["active_weekdays"] = sorted(set(weekdays))
    if "time_goal" in payload.model_fields_set:
        try:
            values["time_goal"] = (
                parse_time_input(payload.time_goal) if payload.time_goal is not None else None
            )
        except TimeParseError as error:
            raise ApplicationError(str(error), "invalid_time") from error
    for field, value in values.items():
        setattr(habit, field, value)
    if payload.select_options is not None:
        # Only a non-empty options list on a non-select habit is an error; an
        # empty list is a no-op (the client sends [] for every non-select save),
        # matching HabitCreate.validate_configuration.
        if payload.select_options and habit.type != "select":
            raise ApplicationError("Only select habits can define options", "invalid_options")
        habit.select_options = build_select_options(payload.select_options)
    if payload.conditional_bands is not None:
        if payload.conditional_bands and habit.type not in {"numeric", "time"}:
            raise ApplicationError(
                "Only numeric and time habits can define conditional bands",
                "invalid_conditional_bands",
            )
        habit.conditional_bands = build_conditional_bands(payload.conditional_bands)
    validate_habit_configuration(habit)
    session.commit()
    return get_habit(session, habit.id)


def reorder_habits(session: Session, payload: HabitReorder) -> list[Habit]:
    habits = list_habits(session, include_archived=True)
    habits_by_id = {habit.id: habit for habit in habits}
    section_order: dict[uuid.UUID, int] = {
        section_id: sort_order
        for section_id, sort_order in session.execute(select(Section.id, Section.sort_order))
    }
    for item in payload.habits:
        habit = habits_by_id.get(item.id)
        if habit is None:
            raise ApplicationError("Habit not found", "habit_not_found", 404)
        if item.section_id not in section_order:
            raise ApplicationError("Section not found", "section_not_found", 404)
        habit.section_id = item.section_id
        habit.sort_order = item.sort_order
    session.commit()
    active = [habit for habit in habits if habit.archived_at is None]
    active.sort(key=lambda habit: (section_order[habit.section_id], habit.sort_order, habit.name))
    return active


def set_archived(session: Session, habit_id: uuid.UUID, archived: bool) -> Habit:
    habit = get_habit(session, habit_id)
    habit.archived_at = datetime.now(UTC) if archived else None
    session.commit()
    return get_habit(session, habit.id)


def list_entries(session: Session, from_date: date, to_date: date) -> list[Entry]:
    if from_date > to_date:
        raise ApplicationError("from must be on or before to", "invalid_date_range")
    return list(
        session.scalars(
            select(Entry)
            .where(Entry.local_date.between(from_date, to_date))
            .options(selectinload(Entry.selected_options))
            .order_by(Entry.local_date, Entry.habit_id)
        )
    )


def set_entry(
    session: Session, habit_id: uuid.UUID, local_date: date, payload: EntryWrite
) -> Entry:
    habit = get_habit(session, habit_id)
    # Off-schedule completions are allowed: a habit may be logged on a weekday
    # outside its active_weekdays (e.g. done early). Such entries are neutral in
    # analytics (streaks/rates count only active days), so recording one never
    # advances or breaks a streak. Future dates remain rejected.
    if local_date > today_for_profile(get_profile(session)):
        raise ApplicationError("Entries cannot be dated in the future", "future_date")

    values: dict[str, object | None] = {
        "boolean_state": None,
        "numeric_value": None,
        "time_value": None,
        "note": payload.note,
    }
    selected_options: list[SelectOption] = []
    note_only = False
    if payload.boolean_state == "skip":
        values["boolean_state"] = "skip"
    elif habit.type == "boolean" and payload.boolean_state == "done":
        values["boolean_state"] = "done"
    elif habit.type == "numeric" and payload.numeric_value is not None:
        values["numeric_value"] = payload.numeric_value
    elif habit.type == "time" and payload.time_value is not None:
        try:
            values["time_value"] = parse_time_input(payload.time_value)
        except TimeParseError as error:
            raise ApplicationError(str(error), "invalid_time") from error
    elif habit.type == "select" and payload.selected_option_ids is not None:
        option_ids = list(dict.fromkeys(payload.selected_option_ids))
        valid = {option.id: option for option in habit.select_options}
        if not option_ids:
            raise ApplicationError("Select entries require at least one option", "invalid_options")
        if any(option_id not in valid for option_id in option_ids):
            raise ApplicationError("Entry includes an unknown select option", "invalid_options")
        if not habit.multi_select and len(option_ids) > 1:
            raise ApplicationError("This habit allows only one option", "too_many_options")
        selected_options = [valid[option_id] for option_id in option_ids]
    elif payload.note is not None and all(
        value is None
        for value in (
            payload.boolean_state,
            payload.numeric_value,
            payload.time_value,
            payload.selected_option_ids,
        )
    ):
        # A note-only write merges: it updates the note but preserves any existing typed
        # value and selected options (mirrors the Home Assistant note-preserving path).
        note_only = True
    else:
        raise ApplicationError(
            f"Payload does not match the {habit.type} habit type", "invalid_entry_payload"
        )

    entry = session.scalar(
        select(Entry)
        .where(Entry.habit_id == habit_id, Entry.local_date == local_date)
        .options(selectinload(Entry.selected_options))
    )
    if entry is None:
        entry = Entry(habit_id=habit_id, local_date=local_date, **values)
        session.add(entry)
        entry.selected_options = selected_options
    elif note_only:
        entry.note = payload.note
    else:
        for field, value in values.items():
            setattr(entry, field, value)
        entry.selected_options = selected_options
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        entry = session.scalar(
            select(Entry)
            .where(Entry.habit_id == habit_id, Entry.local_date == local_date)
            .options(selectinload(Entry.selected_options))
        )
        if entry is None:
            raise ApplicationError(
                "The entry could not be saved", "entry_conflict", 409
            ) from error
        if note_only:
            entry.note = payload.note
        else:
            retry_habit = get_habit(session, habit_id)
            retry_selected: list[SelectOption] = []
            if payload.selected_option_ids:
                valid = {option.id: option for option in retry_habit.select_options}
                retry_selected = [
                    valid[option_id] for option_id in dict.fromkeys(payload.selected_option_ids)
                ]
            for field, value in values.items():
                setattr(entry, field, value)
            entry.selected_options = retry_selected
        session.commit()
    session.refresh(entry)
    return (
        session.scalar(
            select(Entry).where(Entry.id == entry.id).options(selectinload(Entry.selected_options))
        )
        or entry
    )


def set_home_assistant_entry(
    session: Session,
    habit_id: uuid.UUID,
    local_date: date,
    payload: HomeAssistantEntryWrite,
) -> Entry:
    existing = session.scalar(
        select(Entry)
        .where(Entry.habit_id == habit_id, Entry.local_date == local_date)
        .options(selectinload(Entry.selected_options))
    )
    if "note" in payload.model_fields_set:
        note = payload.note
    else:
        note = existing.note if existing else None
    return set_entry(
        session,
        habit_id,
        local_date,
        EntryWrite(
            boolean_state=payload.boolean_state,
            numeric_value=payload.numeric_value,
            time_value=payload.time_value,
            selected_option_ids=payload.selected_option_ids,
            note=note,
        ),
    )


def clear_entry(session: Session, habit_id: uuid.UUID, local_date: date) -> None:
    entry = session.scalar(
        select(Entry).where(Entry.habit_id == habit_id, Entry.local_date == local_date)
    )
    if entry is not None:
        session.delete(entry)
        session.commit()


def build_select_options(items: list[SelectOptionWrite]) -> list[SelectOption]:
    return [
        SelectOption(
            id=item.id or uuid.uuid4(),
            label=item.label,
            color=item.color,
            sort_order=item.sort_order,
        )
        for item in items
    ]


def build_conditional_bands(items: list[ConditionalBandWrite]) -> list[ConditionalBand]:
    bands: list[ConditionalBand] = []
    for item in items:
        try:
            upper_time = parse_time_input(item.upper_time) if item.upper_time is not None else None
        except TimeParseError as error:
            raise ApplicationError(str(error), "invalid_time") from error
        bands.append(
            ConditionalBand(
                id=item.id or uuid.uuid4(),
                color=item.color,
                upper_numeric=item.upper_numeric,
                upper_time=upper_time,
                sort_order=item.sort_order,
            )
        )
    return bands


def validate_habit_configuration(habit: Habit) -> None:
    if habit.type == "select" and not habit.select_options:
        raise ApplicationError("Select habits require at least one option", "invalid_options")
    if habit.type == "numeric":
        allowed = {None, "at_least", "exactly", "at_most"}
        if habit.time_goal is not None or habit.goal_operator not in allowed:
            raise ApplicationError("Invalid numeric goal configuration", "invalid_goal")
        if (habit.numeric_goal is None) != (habit.goal_operator is None):
            raise ApplicationError("Numeric goals require a value and operator", "invalid_goal")
    elif habit.type == "time":
        allowed = {None, "before", "at", "after"}
        if habit.numeric_goal is not None or habit.goal_operator not in allowed:
            raise ApplicationError("Invalid time goal configuration", "invalid_goal")
        if (habit.time_goal is None) != (habit.goal_operator is None):
            raise ApplicationError("Time goals require a time and operator", "invalid_goal")
    elif any(
        value is not None for value in (habit.numeric_goal, habit.time_goal, habit.goal_operator)
    ):
        raise ApplicationError(
            "This habit type cannot define a numeric or time goal", "invalid_goal"
        )

    bands = sorted(habit.conditional_bands, key=lambda band: band.sort_order)
    if habit.conditional_styling_enabled and not bands:
        raise ApplicationError("Conditional styling requires at least one band", "invalid_bands")
    for index, band in enumerate(bands):
        final = index == len(bands) - 1
        bound = band.upper_numeric if habit.type == "numeric" else band.upper_time
        wrong_bound = band.upper_time if habit.type == "numeric" else band.upper_numeric
        if habit.type not in {"numeric", "time"} or wrong_bound is not None:
            raise ApplicationError("Conditional bands do not match the habit type", "invalid_bands")
        if (final and bound is not None) or (not final and bound is None):
            raise ApplicationError("The final conditional band must be unbounded", "invalid_bands")
    numeric_bounds = [band.upper_numeric for band in bands if band.upper_numeric is not None]
    if numeric_bounds != sorted(set(numeric_bounds)):
        raise ApplicationError("Numeric conditional band bounds must increase", "invalid_bands")
    time_bounds = [band.upper_time for band in bands if band.upper_time is not None]
    if time_bounds != sorted(set(time_bounds)):
        raise ApplicationError("Time conditional band bounds must increase", "invalid_bands")


def list_charts(session: Session) -> list[ChartConfig]:
    return list(
        session.scalars(select(ChartConfig).order_by(ChartConfig.sort_order, ChartConfig.name))
    )


def create_chart(session: Session, payload: ChartCreate) -> ChartConfig:
    chart = ChartConfig(**payload.model_dump())
    session.add(chart)
    session.commit()
    session.refresh(chart)
    return chart


def patch_chart(session: Session, chart_id: uuid.UUID, payload: ChartPatch) -> ChartConfig:
    chart = session.get(ChartConfig, chart_id)
    if chart is None:
        raise ApplicationError("Chart not found", "chart_not_found", 404)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(chart, field, value)
    session.commit()
    session.refresh(chart)
    return chart


def delete_chart(session: Session, chart_id: uuid.UUID) -> None:
    chart = session.get(ChartConfig, chart_id)
    if chart is None:
        raise ApplicationError("Chart not found", "chart_not_found", 404)
    session.delete(chart)
    session.commit()
