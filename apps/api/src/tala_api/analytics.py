from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta, tzinfo
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from .models import Entry, Habit
from .schemas import DailyPointRead, HabitStatsRead, StatsRead
from .services import get_profile, list_entries, list_habits, today_for_profile
from .time_values import serialize_time


def date_span(from_date: date, to_date: date) -> list[date]:
    return [from_date + timedelta(days=offset) for offset in range((to_date - from_date).days + 1)]


def local_date(value: datetime, tz: tzinfo | None) -> date:
    # created_at/archived_at are stored in UTC; comparing them against a profile-local
    # day requires converting to the profile timezone first (a UTC .date() can be a day
    # off at evening boundaries in a non-UTC zone).
    if tz is None:
        return value.date()
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(tz).date()


def is_active_day(habit: Habit, day: date, tz: tzinfo | None = None) -> bool:
    created_day = local_date(habit.created_at, tz)
    if day < created_day or day.weekday() not in habit.active_weekdays:
        return False
    return habit.archived_at is None or day <= local_date(habit.archived_at, tz)


def is_tracked(entry: Entry | None) -> bool:
    if entry is None or entry.boolean_state == "skip":
        return False
    return bool(
        entry.boolean_state == "done"
        or entry.numeric_value is not None
        or entry.time_value is not None
        or entry.selected_options
    )


def goal_satisfied(habit: Habit, entry: Entry | None) -> bool | None:
    if entry is None or entry.boolean_state == "skip" or habit.goal_operator is None:
        return None
    if (
        habit.type == "numeric"
        and habit.numeric_goal is not None
        and entry.numeric_value is not None
    ):
        if habit.goal_operator == "at_least":
            return entry.numeric_value >= habit.numeric_goal
        if habit.goal_operator == "exactly":
            return entry.numeric_value == habit.numeric_goal
        if habit.goal_operator == "at_most":
            return entry.numeric_value <= habit.numeric_goal
    if habit.type == "time" and habit.time_goal is not None and entry.time_value is not None:
        if habit.goal_operator == "before":
            return entry.time_value < habit.time_goal
        if habit.goal_operator == "at":
            return entry.time_value == habit.time_goal
        if habit.goal_operator == "after":
            return entry.time_value > habit.time_goal
    return None


def streaks(
    habit: Habit,
    days: list[date],
    entries: dict[date, Entry],
    today: date,
    *,
    goal: bool,
    tz: tzinfo | None = None,
) -> tuple[int, int]:
    run = 0
    best = 0
    for day in days:
        if day > today or not is_active_day(habit, day, tz):
            continue
        entry = entries.get(day)
        if entry is not None and entry.boolean_state == "skip":
            continue
        success = goal_satisfied(habit, entry) is True if goal else is_tracked(entry)
        if success:
            run += 1
            best = max(best, run)
        elif day < today:
            run = 0

    current = 0
    for day in reversed(days):
        if day > today or not is_active_day(habit, day, tz):
            continue
        entry = entries.get(day)
        if entry is not None and entry.boolean_state == "skip":
            continue
        success = goal_satisfied(habit, entry) is True if goal else is_tracked(entry)
        if success:
            current += 1
            continue
        if day == today:
            continue
        break
    return current, best


def latest_value(habit: Habit, entries: dict[date, Entry]) -> str | None:
    for entry in sorted(entries.values(), key=lambda item: item.local_date, reverse=True):
        if entry.boolean_state == "done":
            return "Done"
        if entry.numeric_value is not None:
            rendered = format(entry.numeric_value.normalize(), "f")
            return f"{rendered} {habit.unit}".strip()
        if entry.time_value is not None:
            return serialize_time(entry.time_value)
        if entry.selected_options:
            return ", ".join(option.label for option in entry.selected_options)
    return None


@dataclass
class HabitComputation:
    read: HabitStatsRead
    perfect_by_day: dict[date, bool]


def compute_habit_stats(
    habit: Habit,
    days: list[date],
    entries: dict[date, Entry],
    today: date,
    tz: tzinfo | None = None,
) -> HabitComputation:
    points: list[DailyPointRead] = []
    tracked_days = 0
    possible_days = 0
    goal_days = 0
    goal_possible = 0
    numeric_values: list[Decimal] = []
    perfect_by_day: dict[date, bool] = {}

    for day in days:
        active = is_active_day(habit, day, tz)
        entry = entries.get(day)
        skipped = bool(entry and entry.boolean_state == "skip")
        excluded = not active
        tracked = active and is_tracked(entry)
        goal_met = goal_satisfied(habit, entry) if active else None
        countable = active and not skipped and day <= today
        if countable:
            possible_days += 1
            tracked_days += int(tracked)
            if habit.goal_operator:
                goal_possible += 1
                goal_days += int(goal_met is True)
        if countable and entry is not None and entry.numeric_value is not None:
            numeric_values.append(entry.numeric_value)
        perfect_by_day[day] = bool(active and tracked and (goal_met is not False))
        points.append(
            DailyPointRead(
                date=day,
                tracked=tracked,
                skipped=skipped,
                excluded=excluded,
                goal_met=goal_met,
                numeric_value=entry.numeric_value if entry else None,
                time_value=serialize_time(entry.time_value) if entry else None,
            )
        )

    tracking_current, tracking_best = streaks(habit, days, entries, today, goal=False, tz=tz)
    has_goal = habit.goal_operator is not None
    if has_goal:
        goal_current, goal_best = streaks(habit, days, entries, today, goal=True, tz=tz)
    else:
        goal_current, goal_best = 0, 0
    average = sum(numeric_values, Decimal(0)) / len(numeric_values) if numeric_values else None
    return HabitComputation(
        read=HabitStatsRead(
            habit_id=habit.id,
            name=habit.name,
            type=habit.type,
            unit=habit.unit,
            tracking_current_streak=tracking_current,
            tracking_best_streak=tracking_best,
            goal_current_streak=goal_current if has_goal else None,
            goal_best_streak=goal_best if has_goal else None,
            tracked_days=tracked_days,
            possible_days=possible_days,
            tracking_rate=round(tracked_days * 100 / possible_days) if possible_days else 0,
            goal_days=goal_days if has_goal else None,
            goal_possible_days=goal_possible if has_goal else None,
            goal_rate=round(goal_days * 100 / goal_possible)
            if has_goal and goal_possible
            else None,
            average=average,
            latest_value=latest_value(habit, entries),
            points=points,
        ),
        perfect_by_day=perfect_by_day,
    )


def get_stats(session: Session, from_date: date, to_date: date) -> StatsRead:
    if from_date > to_date:
        from .errors import ApplicationError

        raise ApplicationError("from must be on or before to", "invalid_date_range")
    profile = get_profile(session)
    today = today_for_profile(profile)
    tz = ZoneInfo(profile.timezone)
    days = date_span(from_date, to_date)
    habits = list_habits(session)
    all_entries = list_entries(session, from_date, to_date)
    grouped: dict[object, dict[date, Entry]] = {habit.id: {} for habit in habits}
    for entry in all_entries:
        grouped.setdefault(entry.habit_id, {})[entry.local_date] = entry

    computations = [
        compute_habit_stats(habit, days, grouped.get(habit.id, {}), today, tz) for habit in habits
    ]
    total_tracked = sum(item.read.tracked_days for item in computations)
    total_possible = sum(item.read.possible_days for item in computations)
    total_goal_met = sum(item.read.goal_days or 0 for item in computations)
    total_goal_possible = sum(item.read.goal_possible_days or 0 for item in computations)
    priority = [
        (habit, item) for habit, item in zip(habits, computations, strict=True) if habit.priority
    ]
    perfect_days = 0
    for day in days:
        if day > today:
            continue
        required = []
        for habit, item in priority:
            if not is_active_day(habit, day, tz):
                continue
            priority_entry = grouped.get(habit.id, {}).get(day)
            # A skipped priority habit is a legitimate day off: it is not required
            # for that day and does not block perfection.
            if priority_entry is not None and priority_entry.boolean_state == "skip":
                continue
            required.append((item, priority_entry))
        if required and all(
            priority_entry is not None and item.perfect_by_day.get(day, False)
            for item, priority_entry in required
        ):
            perfect_days += 1
    best = max((item.read.tracking_best_streak for item in computations), default=0)
    best_name = next(
        (
            item.read.name
            for item in computations
            if item.read.tracking_best_streak == best and best
        ),
        None,
    )
    return StatsRead(
        from_date=from_date,
        to_date=to_date,
        total_tracked=total_tracked,
        total_possible=total_possible,
        tracking_rate=round(total_tracked * 100 / total_possible) if total_possible else 0,
        total_goal_met=total_goal_met,
        total_goal_possible=total_goal_possible,
        goal_rate=round(total_goal_met * 100 / total_goal_possible) if total_goal_possible else 0,
        perfect_days=perfect_days,
        best_tracking_streak=best,
        best_tracking_streak_habit=best_name,
        habits=[item.read for item in computations],
    )
