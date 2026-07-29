from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.habit_stats_read import HabitStatsRead


T = TypeVar("T", bound="StatsRead")


@_attrs_define
class StatsRead:
    """
    Attributes:
        best_tracking_streak (int):
        best_tracking_streak_habit (None | str):
        from_date (datetime.date):
        goal_rate (int):
        habits (list[HabitStatsRead]):
        perfect_days (int):
        to_date (datetime.date):
        total_goal_met (int):
        total_goal_possible (int):
        total_possible (int):
        total_tracked (int):
        tracking_rate (int):
    """

    best_tracking_streak: int
    best_tracking_streak_habit: None | str
    from_date: datetime.date
    goal_rate: int
    habits: list[HabitStatsRead]
    perfect_days: int
    to_date: datetime.date
    total_goal_met: int
    total_goal_possible: int
    total_possible: int
    total_tracked: int
    tracking_rate: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        best_tracking_streak = self.best_tracking_streak

        best_tracking_streak_habit: None | str
        best_tracking_streak_habit = self.best_tracking_streak_habit

        from_date = self.from_date.isoformat()

        goal_rate = self.goal_rate

        habits = []
        for habits_item_data in self.habits:
            habits_item = habits_item_data.to_dict()
            habits.append(habits_item)

        perfect_days = self.perfect_days

        to_date = self.to_date.isoformat()

        total_goal_met = self.total_goal_met

        total_goal_possible = self.total_goal_possible

        total_possible = self.total_possible

        total_tracked = self.total_tracked

        tracking_rate = self.tracking_rate

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "best_tracking_streak": best_tracking_streak,
                "best_tracking_streak_habit": best_tracking_streak_habit,
                "from_date": from_date,
                "goal_rate": goal_rate,
                "habits": habits,
                "perfect_days": perfect_days,
                "to_date": to_date,
                "total_goal_met": total_goal_met,
                "total_goal_possible": total_goal_possible,
                "total_possible": total_possible,
                "total_tracked": total_tracked,
                "tracking_rate": tracking_rate,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.habit_stats_read import HabitStatsRead

        d = dict(src_dict)
        best_tracking_streak = d.pop("best_tracking_streak")

        def _parse_best_tracking_streak_habit(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        best_tracking_streak_habit = _parse_best_tracking_streak_habit(d.pop("best_tracking_streak_habit"))

        from_date = datetime.date.fromisoformat(d.pop("from_date"))

        goal_rate = d.pop("goal_rate")

        habits = []
        _habits = d.pop("habits")
        for habits_item_data in _habits:
            habits_item = HabitStatsRead.from_dict(habits_item_data)

            habits.append(habits_item)

        perfect_days = d.pop("perfect_days")

        to_date = datetime.date.fromisoformat(d.pop("to_date"))

        total_goal_met = d.pop("total_goal_met")

        total_goal_possible = d.pop("total_goal_possible")

        total_possible = d.pop("total_possible")

        total_tracked = d.pop("total_tracked")

        tracking_rate = d.pop("tracking_rate")

        stats_read = cls(
            best_tracking_streak=best_tracking_streak,
            best_tracking_streak_habit=best_tracking_streak_habit,
            from_date=from_date,
            goal_rate=goal_rate,
            habits=habits,
            perfect_days=perfect_days,
            to_date=to_date,
            total_goal_met=total_goal_met,
            total_goal_possible=total_goal_possible,
            total_possible=total_possible,
            total_tracked=total_tracked,
            tracking_rate=tracking_rate,
        )

        stats_read.additional_properties = d
        return stats_read

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
