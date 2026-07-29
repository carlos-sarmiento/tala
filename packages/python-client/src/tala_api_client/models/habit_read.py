from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.conditional_band_read import ConditionalBandRead
    from ..models.select_option_read import SelectOptionRead


T = TypeVar("T", bound="HabitRead")


@_attrs_define
class HabitRead:
    """
    Attributes:
        active_weekdays (list[int]):
        archived_at (datetime.datetime | None):
        color (str):
        conditional_bands (list[ConditionalBandRead]):
        conditional_styling_enabled (bool):
        description (None | str):
        goal_operator (None | str):
        id (UUID):
        multi_select (bool):
        name (str):
        numeric_goal (None | str):
        priority (bool):
        section_id (UUID):
        select_options (list[SelectOptionRead]):
        show_streaks (bool):
        sort_order (int):
        streak_gradient (bool):
        time_goal (None | str):
        type_ (str):
        unit (None | str):
    """

    active_weekdays: list[int]
    archived_at: datetime.datetime | None
    color: str
    conditional_bands: list[ConditionalBandRead]
    conditional_styling_enabled: bool
    description: None | str
    goal_operator: None | str
    id: UUID
    multi_select: bool
    name: str
    numeric_goal: None | str
    priority: bool
    section_id: UUID
    select_options: list[SelectOptionRead]
    show_streaks: bool
    sort_order: int
    streak_gradient: bool
    time_goal: None | str
    type_: str
    unit: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        active_weekdays = self.active_weekdays

        archived_at: None | str
        if isinstance(self.archived_at, datetime.datetime):
            archived_at = self.archived_at.isoformat()
        else:
            archived_at = self.archived_at

        color = self.color

        conditional_bands = []
        for conditional_bands_item_data in self.conditional_bands:
            conditional_bands_item = conditional_bands_item_data.to_dict()
            conditional_bands.append(conditional_bands_item)

        conditional_styling_enabled = self.conditional_styling_enabled

        description: None | str
        description = self.description

        goal_operator: None | str
        goal_operator = self.goal_operator

        id = str(self.id)

        multi_select = self.multi_select

        name = self.name

        numeric_goal: None | str
        numeric_goal = self.numeric_goal

        priority = self.priority

        section_id = str(self.section_id)

        select_options = []
        for select_options_item_data in self.select_options:
            select_options_item = select_options_item_data.to_dict()
            select_options.append(select_options_item)

        show_streaks = self.show_streaks

        sort_order = self.sort_order

        streak_gradient = self.streak_gradient

        time_goal: None | str
        time_goal = self.time_goal

        type_ = self.type_

        unit: None | str
        unit = self.unit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "active_weekdays": active_weekdays,
                "archived_at": archived_at,
                "color": color,
                "conditional_bands": conditional_bands,
                "conditional_styling_enabled": conditional_styling_enabled,
                "description": description,
                "goal_operator": goal_operator,
                "id": id,
                "multi_select": multi_select,
                "name": name,
                "numeric_goal": numeric_goal,
                "priority": priority,
                "section_id": section_id,
                "select_options": select_options,
                "show_streaks": show_streaks,
                "sort_order": sort_order,
                "streak_gradient": streak_gradient,
                "time_goal": time_goal,
                "type": type_,
                "unit": unit,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.conditional_band_read import ConditionalBandRead
        from ..models.select_option_read import SelectOptionRead

        d = dict(src_dict)
        active_weekdays = cast(list[int], d.pop("active_weekdays"))

        def _parse_archived_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                archived_at_type_0 = datetime.datetime.fromisoformat(data)

                return archived_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        archived_at = _parse_archived_at(d.pop("archived_at"))

        color = d.pop("color")

        conditional_bands = []
        _conditional_bands = d.pop("conditional_bands")
        for conditional_bands_item_data in _conditional_bands:
            conditional_bands_item = ConditionalBandRead.from_dict(conditional_bands_item_data)

            conditional_bands.append(conditional_bands_item)

        conditional_styling_enabled = d.pop("conditional_styling_enabled")

        def _parse_description(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        description = _parse_description(d.pop("description"))

        def _parse_goal_operator(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        goal_operator = _parse_goal_operator(d.pop("goal_operator"))

        id = UUID(d.pop("id"))

        multi_select = d.pop("multi_select")

        name = d.pop("name")

        def _parse_numeric_goal(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        numeric_goal = _parse_numeric_goal(d.pop("numeric_goal"))

        priority = d.pop("priority")

        section_id = UUID(d.pop("section_id"))

        select_options = []
        _select_options = d.pop("select_options")
        for select_options_item_data in _select_options:
            select_options_item = SelectOptionRead.from_dict(select_options_item_data)

            select_options.append(select_options_item)

        show_streaks = d.pop("show_streaks")

        sort_order = d.pop("sort_order")

        streak_gradient = d.pop("streak_gradient")

        def _parse_time_goal(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        time_goal = _parse_time_goal(d.pop("time_goal"))

        type_ = d.pop("type")

        def _parse_unit(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        unit = _parse_unit(d.pop("unit"))

        habit_read = cls(
            active_weekdays=active_weekdays,
            archived_at=archived_at,
            color=color,
            conditional_bands=conditional_bands,
            conditional_styling_enabled=conditional_styling_enabled,
            description=description,
            goal_operator=goal_operator,
            id=id,
            multi_select=multi_select,
            name=name,
            numeric_goal=numeric_goal,
            priority=priority,
            section_id=section_id,
            select_options=select_options,
            show_streaks=show_streaks,
            sort_order=sort_order,
            streak_gradient=streak_gradient,
            time_goal=time_goal,
            type_=type_,
            unit=unit,
        )

        habit_read.additional_properties = d
        return habit_read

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
