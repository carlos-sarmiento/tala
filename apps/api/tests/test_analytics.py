from __future__ import annotations

import time as clock
import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from habit_ledger_api import analytics
from habit_ledger_api.analytics import compute_habit_stats, get_stats, streaks
from habit_ledger_api.database import build_engine
from habit_ledger_api.models import Base, Entry, Habit, Profile, Section


def habit(
    *,
    habit_type: str = "boolean",
    weekdays: list[int] | None = None,
    goal: Decimal | None = None,
) -> Habit:
    now = datetime(2026, 7, 20, tzinfo=UTC)
    return Habit(
        id=uuid.uuid4(),
        section_id=uuid.uuid4(),
        name="Test habit",
        description=None,
        type=habit_type,
        color="#2563eb",
        sort_order=0,
        active_weekdays=weekdays or list(range(7)),
        priority=True,
        show_streaks=True,
        streak_gradient=True,
        unit=None,
        numeric_goal=goal,
        time_goal=None,
        goal_operator="at_least" if goal is not None else None,
        multi_select=False,
        conditional_styling_enabled=False,
        archived_at=None,
        created_at=now,
        updated_at=now,
    )


def entry(
    habit_id: uuid.UUID,
    day: date,
    *,
    state: str | None = "done",
    value: str | None = None,
    note: str | None = None,
) -> Entry:
    now = datetime(2026, 7, 27, 12, tzinfo=UTC)
    record = Entry(
        id=uuid.uuid4(),
        habit_id=habit_id,
        local_date=day,
        boolean_state=state,
        numeric_value=Decimal(value) if value is not None else None,
        time_value=None,
        note=note,
        created_at=now,
        updated_at=now,
    )
    record.selected_options = []
    return record


def test_streaks_pause_for_skip_and_excluded_days() -> None:
    tracked = habit(weekdays=[0, 1, 2, 3, 4])
    days = [date(2026, 7, 20) + timedelta(days=offset) for offset in range(8)]
    entries = {
        date(2026, 7, 20): entry(tracked.id, date(2026, 7, 20)),
        date(2026, 7, 21): entry(tracked.id, date(2026, 7, 21)),
        date(2026, 7, 22): entry(tracked.id, date(2026, 7, 22), state="skip"),
        date(2026, 7, 23): entry(tracked.id, date(2026, 7, 23)),
        date(2026, 7, 27): entry(tracked.id, date(2026, 7, 27)),
    }

    assert streaks(tracked, days, entries, date(2026, 7, 27), goal=False) == (1, 3)


def test_blank_or_non_goal_today_does_not_break_current_streak() -> None:
    tracked = habit()
    days = [date(2026, 7, 24) + timedelta(days=offset) for offset in range(4)]
    entries = {
        day: entry(tracked.id, day)
        for day in days[:-1]
    }
    entries[days[-1]] = entry(tracked.id, days[-1], state=None, note="Note only")
    assert streaks(tracked, days, entries, days[-1], goal=False) == (3, 3)

    goal_habit = habit(habit_type="numeric", goal=Decimal("8"))
    goal_entries = {
        days[0]: entry(goal_habit.id, days[0], state=None, value="8"),
        days[1]: entry(goal_habit.id, days[1], state=None, value="9"),
        days[2]: entry(goal_habit.id, days[2], state=None, value="8"),
        days[3]: entry(goal_habit.id, days[3], state=None, value="5"),
    }
    assert streaks(goal_habit, days, goal_entries, days[-1], goal=True) == (3, 3)


def test_perfect_days_require_at_least_one_active_priority_habit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(analytics, "today_for_profile", lambda _profile: date(2026, 7, 27))
    engine = build_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        now = datetime(2026, 7, 27, tzinfo=UTC)
        profile = Profile(
            timezone="UTC",
            week_start="monday",
            time_format="24h",
            theme="light",
            created_at=now,
            updated_at=now,
        )
        section = Section(
            name="Core",
            sort_order=0,
            collapsed=False,
            archived_at=None,
            created_at=now,
            updated_at=now,
        )
        session.add_all([profile, section])
        session.flush()
        first = habit(weekdays=[0])
        second = habit(weekdays=[0])
        first.section_id = section.id
        second.section_id = section.id
        first.name = "First"
        second.name = "Second"
        session.add_all([first, second])
        session.flush()
        session.add_all([
            entry(first.id, date(2026, 7, 27)),
            entry(second.id, date(2026, 7, 27)),
        ])
        session.commit()

        monday = get_stats(session, date(2026, 7, 27), date(2026, 7, 27))
        sunday = get_stats(session, date(2026, 7, 26), date(2026, 7, 26))

    assert monday.perfect_days == 1
    assert sunday.perfect_days == 0


@pytest.mark.performance
def test_analytics_scales_to_200_habits_by_2000_days() -> None:
    days = [date(2021, 2, 5) + timedelta(days=offset) for offset in range(2000)]
    template = habit(habit_type="numeric", goal=Decimal("1"))
    entries = {
        day: entry(template.id, day, state=None, value="1")
        for index, day in enumerate(days)
        if index % 2 == 0
    }
    started = clock.perf_counter()
    total_points = 0
    for _ in range(200):
        result = compute_habit_stats(template, days, entries, days[-1])
        total_points += len(result.read.points)
    elapsed = clock.perf_counter() - started

    assert total_points == 400_000
    assert elapsed < 20
