from __future__ import annotations

import argparse
import uuid
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import SessionLocal
from .models import ChartConfig, ConditionalBand, Entry, Habit, Profile, Section, SelectOption

SEED_NAMESPACE = uuid.UUID("8614c04e-48b9-4f47-a10c-c6787ce7e509")
DEFAULT_BASE_DATE = date(2026, 7, 27)


def seed_id(kind: str, name: str) -> uuid.UUID:
    return uuid.uuid5(SEED_NAMESPACE, f"{kind}:{name}")


def seed_database(session: Session, base_date: date = DEFAULT_BASE_DATE) -> None:
    # The baseline migration always creates one default profile, so idempotency keys on
    # the fixture sections instead: if they exist the demo data has already been seeded.
    if session.get(Section, seed_id("section", "routines")) is not None:
        return

    now = datetime(2026, 7, 27, 12, tzinfo=UTC)
    history_start = datetime.combine(base_date - timedelta(days=27), time.min, tzinfo=UTC)
    # Update the existing default profile in place (there is only ever one) rather than
    # inserting a second row; fall back to creating it if the DB has none.
    profile = session.scalar(select(Profile).limit(1))
    if profile is None:
        profile = Profile(id=seed_id("profile", "default"))
        session.add(profile)
    profile.timezone = "America/Chicago"
    profile.week_start = "monday"
    profile.time_format = "12h"
    profile.theme = "light"
    profile.created_at = now
    profile.updated_at = now
    routines = Section(
        id=seed_id("section", "routines"),
        name="Routines",
        sort_order=0,
        created_at=now,
        updated_at=now,
    )
    wellbeing = Section(
        id=seed_id("section", "wellbeing"),
        name="Wellbeing",
        sort_order=1,
        created_at=now,
        updated_at=now,
    )
    session.add_all([routines, wellbeing])

    definitions = [
        ("Exercise", "boolean", "#16a34a", routines, [0, 1, 2, 3, 4], None, None, None, True),
        ("Meditate", "boolean", "#7c3aed", routines, list(range(7)), None, None, None, True),
        (
            "Steps",
            "numeric",
            "#2563eb",
            wellbeing,
            list(range(7)),
            "steps",
            Decimal("10000"),
            "at_least",
            True,
        ),
        (
            "Water",
            "numeric",
            "#0d9488",
            wellbeing,
            list(range(7)),
            "glasses",
            Decimal("8"),
            "at_least",
            True,
        ),
        ("Weight", "numeric", "#d4a017", wellbeing, list(range(7)), "kg", None, None, False),
        ("Wake up", "time", "#dc2626", routines, list(range(7)), None, time(7, 0), "before", True),
        (
            "Wind down",
            "time",
            "#7c3aed",
            routines,
            list(range(7)),
            None,
            time(22, 30),
            "before",
            False,
        ),
        ("Mood", "select", "#d4a017", wellbeing, list(range(7)), None, None, None, False),
        ("Workout", "select", "#16a34a", routines, [0, 1, 2, 3, 4, 5], None, None, None, False),
    ]
    habits: dict[str, Habit] = {}
    for order, (
        name,
        habit_type,
        color,
        section,
        weekdays,
        unit,
        goal,
        operator,
        priority,
    ) in enumerate(definitions):
        habit = Habit(
            id=seed_id("habit", name),
            section=section,
            name=name,
            description=f"Seeded {name.lower()} fixture",
            type=habit_type,
            color=color,
            sort_order=order,
            active_weekdays=weekdays,
            priority=priority,
            show_streaks=True,
            streak_gradient=True,
            unit=unit,
            numeric_goal=goal if habit_type == "numeric" else None,
            time_goal=goal if habit_type == "time" else None,
            goal_operator=operator,
            multi_select=name == "Workout",
            conditional_styling_enabled=name == "Steps",
            created_at=history_start,
            updated_at=now,
        )
        habits[name] = habit
        session.add(habit)

    habits["Steps"].conditional_bands = [
        ConditionalBand(
            id=seed_id("band", "steps-low"),
            color="#fee2e2",
            upper_numeric=Decimal("5000"),
            sort_order=0,
        ),
        ConditionalBand(
            id=seed_id("band", "steps-mid"),
            color="#fef3c7",
            upper_numeric=Decimal("10000"),
            sort_order=1,
        ),
        ConditionalBand(
            id=seed_id("band", "steps-high"), color="#dcfce7", upper_numeric=None, sort_order=2
        ),
    ]

    mood_options = [
        SelectOption(
            id=seed_id("option", f"mood-{label}"), label=label, color=color, sort_order=index
        )
        for index, (label, color) in enumerate(
            [("Great", "#16a34a"), ("Good", "#2563eb"), ("Okay", "#d4a017"), ("Low", "#dc2626")]
        )
    ]
    workout_options = [
        SelectOption(
            id=seed_id("option", f"workout-{label}"), label=label, color=color, sort_order=index
        )
        for index, (label, color) in enumerate(
            [("Strength", "#7c3aed"), ("Cardio", "#dc2626"), ("Mobility", "#0d9488")]
        )
    ]
    habits["Mood"].select_options = mood_options
    habits["Workout"].select_options = workout_options
    session.add_all(
        [
            ChartConfig(
                id=seed_id("chart", "steps-trend"),
                name="Steps trend",
                type="line",
                range_kind="30d",
                config={"habit_ids": [str(habits["Steps"].id)]},
                sort_order=0,
                created_at=now,
                updated_at=now,
            ),
            ChartConfig(
                id=seed_id("chart", "meditation-heatmap"),
                name="Meditation consistency",
                type="heatmap",
                range_kind="90d",
                config={"habit_ids": [str(habits["Meditate"].id)]},
                sort_order=1,
                created_at=now,
                updated_at=now,
            ),
            ChartConfig(
                id=seed_id("chart", "sleep-span"),
                name="Sleep window",
                type="span",
                range_kind="30d",
                config={"habit_ids": [str(habits["Wind down"].id), str(habits["Wake up"].id)]},
                sort_order=2,
                created_at=now,
                updated_at=now,
            ),
        ]
    )
    session.flush()

    def add_entry(name: str, day: date, **values: object) -> Entry:
        entry = Entry(
            id=seed_id("entry", f"{name}:{day.isoformat()}"),
            habit=habits[name],
            local_date=day,
            created_at=now,
            updated_at=now,
            **values,
        )
        session.add(entry)
        return entry

    for offset in range(28):
        day = base_date - timedelta(days=offset)
        weekday = day.weekday()

        if weekday < 5 and offset % 7 != 4:
            add_entry(
                "Exercise", day, boolean_state="done", note="Lunch walk" if offset == 2 else None
            )
        add_entry(
            "Meditate",
            day,
            boolean_state="skip" if offset == 9 else "done",
            note="Travel day" if offset == 9 else None,
        )
        if offset % 8 != 5:
            add_entry("Steps", day, numeric_value=Decimal(4200 + ((offset * 1777) % 10500)))
        add_entry(
            "Water",
            day,
            numeric_value=Decimal("0") if offset == 3 else Decimal(5 + (offset % 6)),
            note="Zero is intentional" if offset == 3 else None,
        )
        if offset % 3 == 0:
            add_entry("Weight", day, numeric_value=Decimal("78.4") + Decimal(offset) / 10)
        add_entry("Wake up", day, time_value=time(6 + (offset % 3), (offset * 7) % 60))
        add_entry(
            "Wind down",
            day,
            time_value=time(0, 30) if offset == 7 else time(21 + (offset % 3), (offset * 11) % 60),
        )
        mood_entry = add_entry("Mood", day)
        mood_entry.selected_options = [mood_options[offset % len(mood_options)]]
        if weekday in habits["Workout"].active_weekdays and offset % 4 != 3:
            workout_entry = add_entry("Workout", day, note="Mixed session" if offset == 6 else None)
            workout_entry.selected_options = [workout_options[offset % 3]]
            if offset % 6 == 0:
                workout_entry.selected_options.append(workout_options[2])

    session.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed deterministic Tala fixtures")
    parser.add_argument("--base-date", type=date.fromisoformat, default=DEFAULT_BASE_DATE)
    args = parser.parse_args()
    with SessionLocal() as session:
        seed_database(session, args.base_date)


if __name__ == "__main__":
    main()
