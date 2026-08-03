from __future__ import annotations

import time as clock
import uuid
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.orm import Session

from tala_api import analytics
from tala_api.analytics import compute_habit_stats, get_stats, is_active_day, streaks
from tala_api.database import build_engine
from tala_api.models import Base, Entry, Habit, Profile, Section


def habit(
    *,
    habit_type: str = "boolean",
    weekdays: list[int] | None = None,
    goal: Decimal | None = None,
    time_goal: time | None = None,
    operator: str | None = None,
    priority: bool = True,
    unit: str | None = None,
    created_at: datetime | None = None,
    archived_at: datetime | None = None,
) -> Habit:
    now = datetime(2026, 7, 20, tzinfo=UTC)
    if operator is not None:
        goal_operator: str | None = operator
    elif goal is not None:
        goal_operator = "at_least"
    elif time_goal is not None:
        goal_operator = "before"
    else:
        goal_operator = None
    return Habit(
        id=uuid.uuid4(),
        section_id=uuid.uuid4(),
        name="Test habit",
        description=None,
        type=habit_type,
        color="#2563eb",
        sort_order=0,
        active_weekdays=weekdays or list(range(7)),
        priority=priority,
        show_streaks=True,
        streak_gradient=True,
        unit=unit,
        numeric_goal=goal,
        time_goal=time_goal,
        goal_operator=goal_operator,
        multi_select=False,
        conditional_styling_enabled=False,
        archived_at=archived_at,
        created_at=created_at or now,
        updated_at=now,
    )


def entry(
    habit_id: uuid.UUID,
    day: date,
    *,
    state: str | None = "done",
    value: str | None = None,
    time_value: time | None = None,
    note: str | None = None,
) -> Entry:
    now = datetime(2026, 7, 27, 12, tzinfo=UTC)
    record = Entry(
        id=uuid.uuid4(),
        habit_id=habit_id,
        local_date=day,
        boolean_state=None if (value is not None or time_value is not None) else state,
        numeric_value=Decimal(value) if value is not None else None,
        time_value=time_value,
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


def test_off_schedule_completion_is_neutral() -> None:
    # Record-only semantics: a done on a non-active weekday must not change
    # streaks, the tracking rate, or perfect days. The off-schedule entry is
    # only stored/displayed; analytics still count scheduled days only.
    tracked = habit(weekdays=[0, 1, 2, 3, 4])  # Mon-Fri
    days = [date(2026, 7, 20) + timedelta(days=offset) for offset in range(7)]  # Mon..Sun
    today = date(2026, 7, 26)  # Sunday
    saturday = date(2026, 7, 25)
    assert is_active_day(tracked, saturday) is False

    scheduled = {
        day: entry(tracked.id, day) for day in days if day.weekday() in (0, 1, 2, 3, 4)
    }
    with_off_schedule = {**scheduled, saturday: entry(tracked.id, saturday)}

    assert streaks(tracked, days, with_off_schedule, today, goal=False) == streaks(
        tracked, days, scheduled, today, goal=False
    )
    base = compute_habit_stats(tracked, days, scheduled, today).read
    off = compute_habit_stats(tracked, days, with_off_schedule, today).read
    assert off.tracking_rate == base.tracking_rate
    assert off.possible_days == base.possible_days
    assert off.tracking_current_streak == base.tracking_current_streak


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


def test_tracking_and_goal_rate_rounding_and_average() -> None:
    tracked = habit(habit_type="numeric", goal=Decimal("8"))
    days = [date(2026, 7, 20) + timedelta(days=offset) for offset in range(8)]
    today = date(2026, 7, 27)
    entries = {
        days[0]: entry(tracked.id, days[0], value="9"),
        days[1]: entry(tracked.id, days[1], value="8"),
        days[2]: entry(tracked.id, days[2], value="7"),
        days[3]: entry(tracked.id, days[3], value="5"),
        days[5]: entry(tracked.id, days[5], value="10"),
        days[6]: entry(tracked.id, days[6], state="skip"),
        days[7]: entry(tracked.id, days[7], value="6"),
    }

    read = compute_habit_stats(tracked, days, entries, today).read

    assert read.possible_days == 7
    assert read.tracked_days == 6
    assert read.tracking_rate == 86  # round(600 / 7)
    assert read.goal_days == 3
    assert read.goal_possible_days == 7
    assert read.goal_rate == 43  # round(300 / 7)
    assert read.average == Decimal("45") / 6


def test_average_excludes_excluded_and_future_days() -> None:
    # FEAT-2: values on inactive weekdays and after today must not feed the average.
    numeric = habit(habit_type="numeric", weekdays=[0, 1, 2, 3, 4])
    days = [date(2026, 7, 20) + timedelta(days=offset) for offset in range(8)]
    today = date(2026, 7, 24)
    entries = {
        date(2026, 7, 20): entry(numeric.id, date(2026, 7, 20), value="4"),
        date(2026, 7, 21): entry(numeric.id, date(2026, 7, 21), value="6"),
        date(2026, 7, 25): entry(numeric.id, date(2026, 7, 25), value="100"),  # Saturday
        date(2026, 7, 27): entry(numeric.id, date(2026, 7, 27), value="200"),  # future
    }

    read = compute_habit_stats(numeric, days, entries, today).read

    assert read.average == Decimal("5")
    assert read.tracked_days == 2
    assert read.possible_days == 5


def test_future_success_does_not_inflate_best_streak() -> None:
    # FEAT-1: the forward best-streak loop must ignore days after today (no counting,
    # no bridging across a future gap).
    tracked = habit()
    days = [date(2026, 7, 20) + timedelta(days=offset) for offset in range(8)]
    today = date(2026, 7, 23)
    entries = {
        date(2026, 7, 21): entry(tracked.id, date(2026, 7, 21)),
        date(2026, 7, 22): entry(tracked.id, date(2026, 7, 22)),
        date(2026, 7, 23): entry(tracked.id, date(2026, 7, 23)),
        date(2026, 7, 26): entry(tracked.id, date(2026, 7, 26)),
        date(2026, 7, 27): entry(tracked.id, date(2026, 7, 27)),
    }

    assert streaks(tracked, days, entries, today, goal=False) == (3, 3)


def test_goal_streaks_for_time_habit() -> None:
    wake = habit(habit_type="time", time_goal=time(7, 0), operator="before")
    days = [date(2026, 7, 24) + timedelta(days=offset) for offset in range(4)]
    today = date(2026, 7, 27)
    entries = {
        days[0]: entry(wake.id, days[0], time_value=time(6, 30)),
        days[1]: entry(wake.id, days[1], time_value=time(6, 45)),
        days[2]: entry(wake.id, days[2], time_value=time(7, 30)),
        days[3]: entry(wake.id, days[3], time_value=time(6, 0)),
    }

    read = compute_habit_stats(wake, days, entries, today).read

    assert read.tracking_best_streak == 4
    assert read.goal_current_streak == 1
    assert read.goal_best_streak == 2


def test_habit_without_goal_reports_null_goal_stats() -> None:
    # FEAT-6: no goal operator means goal streaks/rates are omitted, not zeroed.
    plain = habit()
    days = [date(2026, 7, 24) + timedelta(days=offset) for offset in range(4)]
    entries = {day: entry(plain.id, day) for day in days}

    read = compute_habit_stats(plain, days, entries, days[-1]).read

    assert read.goal_current_streak is None
    assert read.goal_best_streak is None
    assert read.goal_days is None
    assert read.goal_possible_days is None
    assert read.goal_rate is None


def test_is_active_day_converts_timestamps_to_profile_timezone() -> None:
    # FEAT-4: a habit created late evening UTC is active on the earlier local date.
    tz = ZoneInfo("America/Chicago")
    created = habit(created_at=datetime(2026, 7, 20, 2, 0, tzinfo=UTC))
    assert is_active_day(created, date(2026, 7, 19), tz) is True
    assert is_active_day(created, date(2026, 7, 19)) is False  # UTC .date() is 07-20

    archived = habit(
        created_at=datetime(2026, 7, 10, tzinfo=UTC),
        archived_at=datetime(2026, 7, 20, 2, 0, tzinfo=UTC),
    )
    assert is_active_day(archived, date(2026, 7, 20), tz) is False  # local archive is 07-19
    assert is_active_day(archived, date(2026, 7, 20)) is True  # UTC archive is 07-20


def test_skipped_priority_habit_does_not_block_perfect_day(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(analytics, "today_for_profile", lambda _profile: date(2026, 7, 27))
    engine = build_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        now = datetime(2026, 7, 20, tzinfo=UTC)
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
            entry(first.id, date(2026, 7, 20)),
            entry(first.id, date(2026, 7, 27)),
            entry(second.id, date(2026, 7, 27), state="skip"),
        ])
        session.commit()

        stats = get_stats(session, date(2026, 7, 20), date(2026, 7, 27))

    # 07-27: first done, second skipped (excluded) -> perfect. 07-20: second missing -> not.
    assert stats.perfect_days == 1
    assert stats.total_tracked == 2
    assert stats.total_possible == 3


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
