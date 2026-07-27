from __future__ import annotations

import csv
import io
import logging
import uuid
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from .errors import ApplicationError
from .models import (
    ChartConfig,
    ConditionalBand,
    Entry,
    EntrySelectOption,
    Habit,
    Profile,
    Section,
    SelectOption,
)
from .schemas import ImportResult
from .services import validate_habit_configuration
from .time_values import serialize_time

BACKUP_VERSION = 1
logger = logging.getLogger("habit_ledger.backup")


def dt(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def export_snapshot(session: Session) -> dict[str, Any]:
    profiles = list(session.scalars(select(Profile)))
    sections = list(session.scalars(select(Section).order_by(Section.sort_order)))
    habits = list(
        session.scalars(
            select(Habit)
            .options(selectinload(Habit.select_options), selectinload(Habit.conditional_bands))
            .order_by(Habit.sort_order)
        )
    )
    entries = list(
        session.scalars(
            select(Entry).options(selectinload(Entry.selected_options)).order_by(Entry.local_date)
        )
    )
    charts = list(session.scalars(select(ChartConfig).order_by(ChartConfig.sort_order)))
    return {
        "version": BACKUP_VERSION,
        "exported_at": datetime.now().astimezone().isoformat(),
        "profiles": [
            {
                "id": str(profile.id),
                "timezone": profile.timezone,
                "week_start": profile.week_start,
                "time_format": profile.time_format,
                "theme": profile.theme,
                "created_at": dt(profile.created_at),
                "updated_at": dt(profile.updated_at),
            }
            for profile in profiles
        ],
        "sections": [
            {
                "id": str(section.id),
                "name": section.name,
                "sort_order": section.sort_order,
                "collapsed": section.collapsed,
                "archived_at": dt(section.archived_at),
                "created_at": dt(section.created_at),
                "updated_at": dt(section.updated_at),
            }
            for section in sections
        ],
        "habits": [
            {
                "id": str(habit.id),
                "section_id": str(habit.section_id),
                "name": habit.name,
                "description": habit.description,
                "type": habit.type,
                "color": habit.color,
                "sort_order": habit.sort_order,
                "active_weekdays": habit.active_weekdays,
                "priority": habit.priority,
                "show_streaks": habit.show_streaks,
                "streak_gradient": habit.streak_gradient,
                "unit": habit.unit,
                "numeric_goal": str(habit.numeric_goal) if habit.numeric_goal is not None else None,
                "time_goal": serialize_time(habit.time_goal),
                "goal_operator": habit.goal_operator,
                "multi_select": habit.multi_select,
                "conditional_styling_enabled": habit.conditional_styling_enabled,
                "archived_at": dt(habit.archived_at),
                "created_at": dt(habit.created_at),
                "updated_at": dt(habit.updated_at),
                "select_options": [
                    {
                        "id": str(option.id),
                        "label": option.label,
                        "color": option.color,
                        "sort_order": option.sort_order,
                    }
                    for option in habit.select_options
                ],
                "conditional_bands": [
                    {
                        "id": str(band.id),
                        "color": band.color,
                        "upper_numeric": (
                            str(band.upper_numeric) if band.upper_numeric is not None else None
                        ),
                        "upper_time": serialize_time(band.upper_time),
                        "sort_order": band.sort_order,
                    }
                    for band in habit.conditional_bands
                ],
            }
            for habit in habits
        ],
        "entries": [
            {
                "id": str(entry.id),
                "habit_id": str(entry.habit_id),
                "local_date": entry.local_date.isoformat(),
                "boolean_state": entry.boolean_state,
                "numeric_value": (
                    str(entry.numeric_value) if entry.numeric_value is not None else None
                ),
                "time_value": serialize_time(entry.time_value),
                "note": entry.note,
                "selected_option_ids": [str(option.id) for option in entry.selected_options],
                "created_at": dt(entry.created_at),
                "updated_at": dt(entry.updated_at),
            }
            for entry in entries
        ],
        "charts": [
            {
                "id": str(chart.id),
                "name": chart.name,
                "type": chart.type,
                "range_kind": chart.range_kind,
                "config": chart.config,
                "sort_order": chart.sort_order,
                "created_at": dt(chart.created_at),
                "updated_at": dt(chart.updated_at),
            }
            for chart in charts
        ],
    }


def export_csv(session: Session) -> str:
    snapshot = export_snapshot(session)
    habits = {habit["id"]: habit for habit in snapshot["habits"]}
    options = {
        option["id"]: option["label"]
        for habit in snapshot["habits"]
        for option in habit["select_options"]
    }
    stream = io.StringIO()
    writer = csv.DictWriter(
        stream,
        fieldnames=[
            "date",
            "habit_id",
            "habit",
            "type",
            "unit",
            "state",
            "goal_met",
            "boolean_state",
            "numeric_value",
            "time_value",
            "select_values",
            "note",
        ],
    )
    writer.writeheader()
    for entry in snapshot["entries"]:
        habit = habits[entry["habit_id"]]
        if entry["boolean_state"] == "skip":
            state = "skip"
        elif entry["boolean_state"] == "done":
            state = "done"
        elif any(
            entry[field]
            for field in ("numeric_value", "time_value", "selected_option_ids")
        ):
            state = "value"
        else:
            state = "note"
        goal_met = csv_goal_result(habit, entry)
        writer.writerow(
            {
                "date": entry["local_date"],
                "habit_id": entry["habit_id"],
                "habit": habit["name"],
                "type": habit["type"],
                "unit": habit["unit"] or "",
                "state": state,
                "goal_met": "" if goal_met is None else str(goal_met).lower(),
                "boolean_state": entry["boolean_state"] or "",
                "numeric_value": entry["numeric_value"] or "",
                "time_value": entry["time_value"] or "",
                "select_values": ", ".join(
                    options[option_id] for option_id in entry["selected_option_ids"]
                ),
                "note": entry["note"] or "",
            }
        )
    return stream.getvalue()


def csv_goal_result(habit: dict[str, Any], entry: dict[str, Any]) -> bool | None:
    operator = habit["goal_operator"]
    if operator is None or entry["boolean_state"] == "skip":
        return None
    if habit["type"] == "numeric" and entry["numeric_value"] is not None:
        numeric_value = Decimal(entry["numeric_value"])
        numeric_goal = Decimal(habit["numeric_goal"])
        if operator == "at_least":
            return numeric_value >= numeric_goal
        if operator == "exactly":
            return numeric_value == numeric_goal
        if operator == "at_most":
            return numeric_value <= numeric_goal
    if habit["type"] == "time" and entry["time_value"] is not None:
        time_value = parse_time(entry["time_value"])
        time_goal = parse_time(habit["time_goal"])
        if time_value is None or time_goal is None:
            return None
        if operator == "before":
            return time_value < time_goal
        if operator == "at":
            return time_value == time_goal
        if operator == "after":
            return time_value > time_goal
    return None


def parse_datetime(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def parse_time(value: str | None) -> time | None:
    return time.fromisoformat(value) if value else None


def import_snapshot(session: Session, snapshot: dict[str, Any]) -> ImportResult:
    if snapshot.get("version") != BACKUP_VERSION:
        raise ApplicationError("Unsupported backup version", "unsupported_backup_version")
    required = ("profiles", "sections", "habits", "entries", "charts")
    if any(not isinstance(snapshot.get(key), list) for key in required):
        raise ApplicationError("Backup is missing required collections", "invalid_backup")
    if len(snapshot["profiles"]) != 1:
        raise ApplicationError("Backup must contain exactly one profile", "invalid_backup")
    try:
        for model in (
            EntrySelectOption,
            Entry,
            ConditionalBand,
            SelectOption,
            Habit,
            Section,
            ChartConfig,
            Profile,
        ):
            session.execute(delete(model))

        for item in snapshot["profiles"]:
            ZoneInfo(item["timezone"])
            if item["week_start"] not in {"saturday", "sunday", "monday"}:
                raise ValueError("invalid week start")
            if item["time_format"] not in {"12h", "24h"}:
                raise ValueError("invalid time format")
            if item["theme"] not in {"system", "light", "dark"}:
                raise ValueError("invalid theme")
            session.add(
                Profile(
                    id=uuid.UUID(item["id"]),
                    timezone=item["timezone"],
                    week_start=item["week_start"],
                    time_format=item["time_format"],
                    theme=item["theme"],
                    created_at=parse_datetime(item["created_at"]),
                    updated_at=parse_datetime(item["updated_at"]),
                )
            )
        for item in snapshot["sections"]:
            session.add(
                Section(
                    id=uuid.UUID(item["id"]),
                    name=item["name"],
                    sort_order=item["sort_order"],
                    collapsed=item["collapsed"],
                    archived_at=parse_datetime(item["archived_at"]),
                    created_at=parse_datetime(item["created_at"]),
                    updated_at=parse_datetime(item["updated_at"]),
                )
            )
        option_by_id: dict[uuid.UUID, SelectOption] = {}
        for item in snapshot["habits"]:
            habit = Habit(
                id=uuid.UUID(item["id"]),
                section_id=uuid.UUID(item["section_id"]),
                name=item["name"],
                description=item["description"],
                type=item["type"],
                color=item["color"],
                sort_order=item["sort_order"],
                active_weekdays=item["active_weekdays"],
                priority=item["priority"],
                show_streaks=item["show_streaks"],
                streak_gradient=item["streak_gradient"],
                unit=item["unit"],
                numeric_goal=(
                    Decimal(item["numeric_goal"]) if item["numeric_goal"] is not None else None
                ),
                time_goal=parse_time(item["time_goal"]),
                goal_operator=item["goal_operator"],
                multi_select=item["multi_select"],
                conditional_styling_enabled=item["conditional_styling_enabled"],
                archived_at=parse_datetime(item["archived_at"]),
                created_at=parse_datetime(item["created_at"]),
                updated_at=parse_datetime(item["updated_at"]),
            )
            for option_item in item["select_options"]:
                option = SelectOption(
                    id=uuid.UUID(option_item["id"]),
                    label=option_item["label"],
                    color=option_item["color"],
                    sort_order=option_item["sort_order"],
                )
                option_by_id[option.id] = option
                habit.select_options.append(option)
            for band_item in item["conditional_bands"]:
                habit.conditional_bands.append(
                    ConditionalBand(
                        id=uuid.UUID(band_item["id"]),
                        color=band_item["color"],
                        upper_numeric=(
                            Decimal(band_item["upper_numeric"])
                            if band_item["upper_numeric"] is not None
                            else None
                        ),
                        upper_time=parse_time(band_item["upper_time"]),
                        sort_order=band_item["sort_order"],
                    )
                )
            validate_habit_configuration(habit)
            session.add(habit)
        session.flush()
        for item in snapshot["entries"]:
            entry = Entry(
                id=uuid.UUID(item["id"]),
                habit_id=uuid.UUID(item["habit_id"]),
                local_date=date.fromisoformat(item["local_date"]),
                boolean_state=item["boolean_state"],
                numeric_value=(
                    Decimal(item["numeric_value"]) if item["numeric_value"] is not None else None
                ),
                time_value=parse_time(item["time_value"]),
                note=item["note"],
                created_at=parse_datetime(item["created_at"]),
                updated_at=parse_datetime(item["updated_at"]),
            )
            entry.selected_options = [
                option_by_id[uuid.UUID(option_id)] for option_id in item["selected_option_ids"]
            ]
            session.add(entry)
        for item in snapshot["charts"]:
            session.add(
                ChartConfig(
                    id=uuid.UUID(item["id"]),
                    name=item["name"],
                    type=item["type"],
                    range_kind=item["range_kind"],
                    config=item["config"],
                    sort_order=item["sort_order"],
                    created_at=parse_datetime(item["created_at"]),
                    updated_at=parse_datetime(item["updated_at"]),
                )
            )
        session.commit()
    except ApplicationError:
        session.rollback()
        logger.exception("Backup import failed application validation")
        raise
    except (KeyError, TypeError, ValueError, SQLAlchemyError) as error:
        session.rollback()
        logger.exception("Backup import failed validation or persistence")
        raise ApplicationError("Backup content is invalid", "invalid_backup") from error
    return ImportResult(
        imported_profiles=len(snapshot["profiles"]),
        imported_sections=len(snapshot["sections"]),
        imported_habits=len(snapshot["habits"]),
        imported_entries=len(snapshot["entries"]),
        imported_charts=len(snapshot["charts"]),
    )
