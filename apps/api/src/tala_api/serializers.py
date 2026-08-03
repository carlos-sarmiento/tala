from __future__ import annotations

from .models import ConditionalBand, Entry, Habit
from .schemas import ConditionalBandRead, EntryRead, HabitRead, SelectOptionRead
from .time_values import serialize_time


def habit_read(habit: Habit) -> HabitRead:
    return HabitRead(
        id=habit.id,
        section_id=habit.section_id,
        name=habit.name,
        description=habit.description,
        type=habit.type,
        color=habit.color,
        sort_order=habit.sort_order,
        active_weekdays=habit.active_weekdays,
        priority=habit.priority,
        show_streaks=habit.show_streaks,
        streak_gradient=habit.streak_gradient,
        unit=habit.unit,
        numeric_goal=habit.numeric_goal,
        time_goal=serialize_time(habit.time_goal),
        goal_operator=habit.goal_operator,
        multi_select=habit.multi_select,
        conditional_styling_enabled=habit.conditional_styling_enabled,
        archived_at=habit.archived_at,
        select_options=[SelectOptionRead.model_validate(option) for option in habit.select_options],
        conditional_bands=[conditional_band_read(band) for band in habit.conditional_bands],
    )


def conditional_band_read(band: ConditionalBand) -> ConditionalBandRead:
    return ConditionalBandRead(
        id=band.id,
        color=band.color,
        upper_numeric=band.upper_numeric,
        upper_time=serialize_time(band.upper_time),
        sort_order=band.sort_order,
    )


def entry_read(entry: Entry) -> EntryRead:
    return EntryRead(
        id=entry.id,
        habit_id=entry.habit_id,
        local_date=entry.local_date,
        boolean_state=entry.boolean_state,
        numeric_value=entry.numeric_value,
        time_value=serialize_time(entry.time_value),
        note=entry.note,
        selected_option_ids=[option.id for option in entry.selected_options],
        created_at=entry.created_at,
        updated_at=entry.updated_at,
    )
