from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.habit_create_type import HabitCreateType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.conditional_band_write import ConditionalBandWrite
    from ..models.select_option_write import SelectOptionWrite


T = TypeVar("T", bound="HabitCreate")


@_attrs_define
class HabitCreate:
    """
    Attributes:
        color (str):
        name (str):
        section_id (UUID):
        type_ (HabitCreateType):
        active_weekdays (list[int] | Unset):
        conditional_bands (list[ConditionalBandWrite] | Unset):
        conditional_styling_enabled (bool | Unset):  Default: False.
        description (None | str | Unset):
        goal_operator (None | str | Unset):
        multi_select (bool | Unset):  Default: False.
        numeric_goal (float | None | str | Unset):
        priority (bool | Unset):  Default: False.
        select_options (list[SelectOptionWrite] | Unset):
        show_streaks (bool | Unset):  Default: True.
        sort_order (int | Unset):  Default: 0.
        streak_gradient (bool | Unset):  Default: True.
        time_goal (None | str | Unset):
        unit (None | str | Unset):
    """

    color: str
    name: str
    section_id: UUID
    type_: HabitCreateType
    active_weekdays: list[int] | Unset = UNSET
    conditional_bands: list[ConditionalBandWrite] | Unset = UNSET
    conditional_styling_enabled: bool | Unset = False
    description: None | str | Unset = UNSET
    goal_operator: None | str | Unset = UNSET
    multi_select: bool | Unset = False
    numeric_goal: float | None | str | Unset = UNSET
    priority: bool | Unset = False
    select_options: list[SelectOptionWrite] | Unset = UNSET
    show_streaks: bool | Unset = True
    sort_order: int | Unset = 0
    streak_gradient: bool | Unset = True
    time_goal: None | str | Unset = UNSET
    unit: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        color = self.color

        name = self.name

        section_id = str(self.section_id)

        type_ = self.type_.value

        active_weekdays: list[int] | Unset = UNSET
        if not isinstance(self.active_weekdays, Unset):
            active_weekdays = self.active_weekdays

        conditional_bands: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.conditional_bands, Unset):
            conditional_bands = []
            for conditional_bands_item_data in self.conditional_bands:
                conditional_bands_item = conditional_bands_item_data.to_dict()
                conditional_bands.append(conditional_bands_item)

        conditional_styling_enabled = self.conditional_styling_enabled

        description: None | str | Unset
        if isinstance(self.description, Unset):
            description = UNSET
        else:
            description = self.description

        goal_operator: None | str | Unset
        if isinstance(self.goal_operator, Unset):
            goal_operator = UNSET
        else:
            goal_operator = self.goal_operator

        multi_select = self.multi_select

        numeric_goal: float | None | str | Unset
        if isinstance(self.numeric_goal, Unset):
            numeric_goal = UNSET
        else:
            numeric_goal = self.numeric_goal

        priority = self.priority

        select_options: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.select_options, Unset):
            select_options = []
            for select_options_item_data in self.select_options:
                select_options_item = select_options_item_data.to_dict()
                select_options.append(select_options_item)

        show_streaks = self.show_streaks

        sort_order = self.sort_order

        streak_gradient = self.streak_gradient

        time_goal: None | str | Unset
        if isinstance(self.time_goal, Unset):
            time_goal = UNSET
        else:
            time_goal = self.time_goal

        unit: None | str | Unset
        if isinstance(self.unit, Unset):
            unit = UNSET
        else:
            unit = self.unit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "color": color,
                "name": name,
                "section_id": section_id,
                "type": type_,
            }
        )
        if active_weekdays is not UNSET:
            field_dict["active_weekdays"] = active_weekdays
        if conditional_bands is not UNSET:
            field_dict["conditional_bands"] = conditional_bands
        if conditional_styling_enabled is not UNSET:
            field_dict["conditional_styling_enabled"] = conditional_styling_enabled
        if description is not UNSET:
            field_dict["description"] = description
        if goal_operator is not UNSET:
            field_dict["goal_operator"] = goal_operator
        if multi_select is not UNSET:
            field_dict["multi_select"] = multi_select
        if numeric_goal is not UNSET:
            field_dict["numeric_goal"] = numeric_goal
        if priority is not UNSET:
            field_dict["priority"] = priority
        if select_options is not UNSET:
            field_dict["select_options"] = select_options
        if show_streaks is not UNSET:
            field_dict["show_streaks"] = show_streaks
        if sort_order is not UNSET:
            field_dict["sort_order"] = sort_order
        if streak_gradient is not UNSET:
            field_dict["streak_gradient"] = streak_gradient
        if time_goal is not UNSET:
            field_dict["time_goal"] = time_goal
        if unit is not UNSET:
            field_dict["unit"] = unit

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.conditional_band_write import ConditionalBandWrite
        from ..models.select_option_write import SelectOptionWrite

        d = dict(src_dict)
        color = d.pop("color")

        name = d.pop("name")

        section_id = UUID(d.pop("section_id"))

        type_ = HabitCreateType(d.pop("type"))

        active_weekdays = cast(list[int], d.pop("active_weekdays", UNSET))

        _conditional_bands = d.pop("conditional_bands", UNSET)
        conditional_bands: list[ConditionalBandWrite] | Unset = UNSET
        if _conditional_bands is not UNSET:
            conditional_bands = []
            for conditional_bands_item_data in _conditional_bands:
                conditional_bands_item = ConditionalBandWrite.from_dict(conditional_bands_item_data)

                conditional_bands.append(conditional_bands_item)

        conditional_styling_enabled = d.pop("conditional_styling_enabled", UNSET)

        def _parse_description(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        description = _parse_description(d.pop("description", UNSET))

        def _parse_goal_operator(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        goal_operator = _parse_goal_operator(d.pop("goal_operator", UNSET))

        multi_select = d.pop("multi_select", UNSET)

        def _parse_numeric_goal(data: object) -> float | None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | str | Unset, data)

        numeric_goal = _parse_numeric_goal(d.pop("numeric_goal", UNSET))

        priority = d.pop("priority", UNSET)

        _select_options = d.pop("select_options", UNSET)
        select_options: list[SelectOptionWrite] | Unset = UNSET
        if _select_options is not UNSET:
            select_options = []
            for select_options_item_data in _select_options:
                select_options_item = SelectOptionWrite.from_dict(select_options_item_data)

                select_options.append(select_options_item)

        show_streaks = d.pop("show_streaks", UNSET)

        sort_order = d.pop("sort_order", UNSET)

        streak_gradient = d.pop("streak_gradient", UNSET)

        def _parse_time_goal(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        time_goal = _parse_time_goal(d.pop("time_goal", UNSET))

        def _parse_unit(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        unit = _parse_unit(d.pop("unit", UNSET))

        habit_create = cls(
            color=color,
            name=name,
            section_id=section_id,
            type_=type_,
            active_weekdays=active_weekdays,
            conditional_bands=conditional_bands,
            conditional_styling_enabled=conditional_styling_enabled,
            description=description,
            goal_operator=goal_operator,
            multi_select=multi_select,
            numeric_goal=numeric_goal,
            priority=priority,
            select_options=select_options,
            show_streaks=show_streaks,
            sort_order=sort_order,
            streak_gradient=streak_gradient,
            time_goal=time_goal,
            unit=unit,
        )

        habit_create.additional_properties = d
        return habit_create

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
