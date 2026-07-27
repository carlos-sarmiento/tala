from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .errors import ApplicationError
from .models import Entry, Habit, Profile, Section
from .schemas import EntryWrite, HabitCreate, HabitPatch, HabitReorder, SectionCreate, SectionPatch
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


def list_sections(session: Session) -> list[Section]:
    return list(
        session.scalars(
            select(Section)
            .where(Section.archived_at.is_(None))
            .order_by(Section.sort_order, Section.name)
        )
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
    values = payload.model_dump(exclude={"time_goal"})
    if payload.time_goal is not None:
        try:
            values["time_goal"] = parse_time_input(payload.time_goal)
        except TimeParseError as error:
            raise ApplicationError(str(error), "invalid_time") from error
    habit = Habit(**values)
    session.add(habit)
    session.commit()
    return get_habit(session, habit.id)


def patch_habit(session: Session, habit_id: uuid.UUID, payload: HabitPatch) -> Habit:
    habit = get_habit(session, habit_id)
    values = payload.model_dump(exclude_unset=True, exclude={"time_goal"})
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
    session.commit()
    return get_habit(session, habit.id)


def reorder_habits(session: Session, payload: HabitReorder) -> list[Habit]:
    habits_by_id = {habit.id: habit for habit in list_habits(session, include_archived=True)}
    for item in payload.habits:
        habit = habits_by_id.get(item.id)
        if habit is None:
            raise ApplicationError("Habit not found", "habit_not_found", 404)
        habit.section_id = item.section_id
        habit.sort_order = item.sort_order
    session.commit()
    return list_habits(session)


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
    if local_date.weekday() not in habit.active_weekdays:
        raise ApplicationError(f"{habit.name} is excluded on this weekday", "excluded_day", 409)

    values: dict[str, object | None] = {
        "boolean_state": None,
        "numeric_value": None,
        "time_value": None,
        "note": payload.note,
    }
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
    else:
        for field, value in values.items():
            setattr(entry, field, value)
        entry.selected_options.clear()
    session.commit()
    session.refresh(entry)
    return (
        session.scalar(
            select(Entry).where(Entry.id == entry.id).options(selectinload(Entry.selected_options))
        )
        or entry
    )


def clear_entry(session: Session, habit_id: uuid.UUID, local_date: date) -> None:
    entry = session.scalar(
        select(Entry).where(Entry.habit_id == habit_id, Entry.local_date == local_date)
    )
    if entry is not None:
        session.delete(entry)
        session.commit()
