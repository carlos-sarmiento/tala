from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.daily_point_read import DailyPointRead


T = TypeVar("T", bound="HabitStatsRead")


@_attrs_define
class HabitStatsRead:
    """
    Attributes:
        average (None | str):
        goal_best_streak (int | None):
        goal_current_streak (int | None):
        goal_days (int | None):
        goal_possible_days (int | None):
        goal_rate (int | None):
        habit_id (UUID):
        latest_value (None | str):
        name (str):
        points (list[DailyPointRead]):
        possible_days (int):
        tracked_days (int):
        tracking_best_streak (int):
        tracking_current_streak (int):
        tracking_rate (int):
        type_ (str):
        unit (None | str):
    """

    average: None | str
    goal_best_streak: int | None
    goal_current_streak: int | None
    goal_days: int | None
    goal_possible_days: int | None
    goal_rate: int | None
    habit_id: UUID
    latest_value: None | str
    name: str
    points: list[DailyPointRead]
    possible_days: int
    tracked_days: int
    tracking_best_streak: int
    tracking_current_streak: int
    tracking_rate: int
    type_: str
    unit: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        average: None | str
        average = self.average

        goal_best_streak: int | None
        goal_best_streak = self.goal_best_streak

        goal_current_streak: int | None
        goal_current_streak = self.goal_current_streak

        goal_days: int | None
        goal_days = self.goal_days

        goal_possible_days: int | None
        goal_possible_days = self.goal_possible_days

        goal_rate: int | None
        goal_rate = self.goal_rate

        habit_id = str(self.habit_id)

        latest_value: None | str
        latest_value = self.latest_value

        name = self.name

        points = []
        for points_item_data in self.points:
            points_item = points_item_data.to_dict()
            points.append(points_item)

        possible_days = self.possible_days

        tracked_days = self.tracked_days

        tracking_best_streak = self.tracking_best_streak

        tracking_current_streak = self.tracking_current_streak

        tracking_rate = self.tracking_rate

        type_ = self.type_

        unit: None | str
        unit = self.unit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "average": average,
                "goal_best_streak": goal_best_streak,
                "goal_current_streak": goal_current_streak,
                "goal_days": goal_days,
                "goal_possible_days": goal_possible_days,
                "goal_rate": goal_rate,
                "habit_id": habit_id,
                "latest_value": latest_value,
                "name": name,
                "points": points,
                "possible_days": possible_days,
                "tracked_days": tracked_days,
                "tracking_best_streak": tracking_best_streak,
                "tracking_current_streak": tracking_current_streak,
                "tracking_rate": tracking_rate,
                "type": type_,
                "unit": unit,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.daily_point_read import DailyPointRead

        d = dict(src_dict)

        def _parse_average(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        average = _parse_average(d.pop("average"))

        def _parse_goal_best_streak(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        goal_best_streak = _parse_goal_best_streak(d.pop("goal_best_streak"))

        def _parse_goal_current_streak(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        goal_current_streak = _parse_goal_current_streak(d.pop("goal_current_streak"))

        def _parse_goal_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        goal_days = _parse_goal_days(d.pop("goal_days"))

        def _parse_goal_possible_days(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        goal_possible_days = _parse_goal_possible_days(d.pop("goal_possible_days"))

        def _parse_goal_rate(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        goal_rate = _parse_goal_rate(d.pop("goal_rate"))

        habit_id = UUID(d.pop("habit_id"))

        def _parse_latest_value(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        latest_value = _parse_latest_value(d.pop("latest_value"))

        name = d.pop("name")

        points = []
        _points = d.pop("points")
        for points_item_data in _points:
            points_item = DailyPointRead.from_dict(points_item_data)

            points.append(points_item)

        possible_days = d.pop("possible_days")

        tracked_days = d.pop("tracked_days")

        tracking_best_streak = d.pop("tracking_best_streak")

        tracking_current_streak = d.pop("tracking_current_streak")

        tracking_rate = d.pop("tracking_rate")

        type_ = d.pop("type")

        def _parse_unit(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        unit = _parse_unit(d.pop("unit"))

        habit_stats_read = cls(
            average=average,
            goal_best_streak=goal_best_streak,
            goal_current_streak=goal_current_streak,
            goal_days=goal_days,
            goal_possible_days=goal_possible_days,
            goal_rate=goal_rate,
            habit_id=habit_id,
            latest_value=latest_value,
            name=name,
            points=points,
            possible_days=possible_days,
            tracked_days=tracked_days,
            tracking_best_streak=tracking_best_streak,
            tracking_current_streak=tracking_current_streak,
            tracking_rate=tracking_rate,
            type_=type_,
            unit=unit,
        )

        habit_stats_read.additional_properties = d
        return habit_stats_read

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
