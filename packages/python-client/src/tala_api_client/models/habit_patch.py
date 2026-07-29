from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.conditional_band_write import ConditionalBandWrite
    from ..models.select_option_write import SelectOptionWrite


T = TypeVar("T", bound="HabitPatch")


@_attrs_define
class HabitPatch:
    """
    Attributes:
        active_weekdays (list[int] | None | Unset):
        color (None | str | Unset):
        conditional_bands (list[ConditionalBandWrite] | None | Unset):
        conditional_styling_enabled (bool | None | Unset):
        description (None | str | Unset):
        goal_operator (None | str | Unset):
        multi_select (bool | None | Unset):
        name (None | str | Unset):
        numeric_goal (float | None | str | Unset):
        priority (bool | None | Unset):
        section_id (None | Unset | UUID):
        select_options (list[SelectOptionWrite] | None | Unset):
        show_streaks (bool | None | Unset):
        sort_order (int | None | Unset):
        streak_gradient (bool | None | Unset):
        time_goal (None | str | Unset):
        unit (None | str | Unset):
    """

    active_weekdays: list[int] | None | Unset = UNSET
    color: None | str | Unset = UNSET
    conditional_bands: list[ConditionalBandWrite] | None | Unset = UNSET
    conditional_styling_enabled: bool | None | Unset = UNSET
    description: None | str | Unset = UNSET
    goal_operator: None | str | Unset = UNSET
    multi_select: bool | None | Unset = UNSET
    name: None | str | Unset = UNSET
    numeric_goal: float | None | str | Unset = UNSET
    priority: bool | None | Unset = UNSET
    section_id: None | Unset | UUID = UNSET
    select_options: list[SelectOptionWrite] | None | Unset = UNSET
    show_streaks: bool | None | Unset = UNSET
    sort_order: int | None | Unset = UNSET
    streak_gradient: bool | None | Unset = UNSET
    time_goal: None | str | Unset = UNSET
    unit: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        active_weekdays: list[int] | None | Unset
        if isinstance(self.active_weekdays, Unset):
            active_weekdays = UNSET
        elif isinstance(self.active_weekdays, list):
            active_weekdays = self.active_weekdays

        else:
            active_weekdays = self.active_weekdays

        color: None | str | Unset
        if isinstance(self.color, Unset):
            color = UNSET
        else:
            color = self.color

        conditional_bands: list[dict[str, Any]] | None | Unset
        if isinstance(self.conditional_bands, Unset):
            conditional_bands = UNSET
        elif isinstance(self.conditional_bands, list):
            conditional_bands = []
            for conditional_bands_type_0_item_data in self.conditional_bands:
                conditional_bands_type_0_item = conditional_bands_type_0_item_data.to_dict()
                conditional_bands.append(conditional_bands_type_0_item)

        else:
            conditional_bands = self.conditional_bands

        conditional_styling_enabled: bool | None | Unset
        if isinstance(self.conditional_styling_enabled, Unset):
            conditional_styling_enabled = UNSET
        else:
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

        multi_select: bool | None | Unset
        if isinstance(self.multi_select, Unset):
            multi_select = UNSET
        else:
            multi_select = self.multi_select

        name: None | str | Unset
        if isinstance(self.name, Unset):
            name = UNSET
        else:
            name = self.name

        numeric_goal: float | None | str | Unset
        if isinstance(self.numeric_goal, Unset):
            numeric_goal = UNSET
        else:
            numeric_goal = self.numeric_goal

        priority: bool | None | Unset
        if isinstance(self.priority, Unset):
            priority = UNSET
        else:
            priority = self.priority

        section_id: None | str | Unset
        if isinstance(self.section_id, Unset):
            section_id = UNSET
        elif isinstance(self.section_id, UUID):
            section_id = str(self.section_id)
        else:
            section_id = self.section_id

        select_options: list[dict[str, Any]] | None | Unset
        if isinstance(self.select_options, Unset):
            select_options = UNSET
        elif isinstance(self.select_options, list):
            select_options = []
            for select_options_type_0_item_data in self.select_options:
                select_options_type_0_item = select_options_type_0_item_data.to_dict()
                select_options.append(select_options_type_0_item)

        else:
            select_options = self.select_options

        show_streaks: bool | None | Unset
        if isinstance(self.show_streaks, Unset):
            show_streaks = UNSET
        else:
            show_streaks = self.show_streaks

        sort_order: int | None | Unset
        if isinstance(self.sort_order, Unset):
            sort_order = UNSET
        else:
            sort_order = self.sort_order

        streak_gradient: bool | None | Unset
        if isinstance(self.streak_gradient, Unset):
            streak_gradient = UNSET
        else:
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
        field_dict.update({})
        if active_weekdays is not UNSET:
            field_dict["active_weekdays"] = active_weekdays
        if color is not UNSET:
            field_dict["color"] = color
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
        if name is not UNSET:
            field_dict["name"] = name
        if numeric_goal is not UNSET:
            field_dict["numeric_goal"] = numeric_goal
        if priority is not UNSET:
            field_dict["priority"] = priority
        if section_id is not UNSET:
            field_dict["section_id"] = section_id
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

        def _parse_active_weekdays(data: object) -> list[int] | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                active_weekdays_type_0 = cast(list[int], data)

                return active_weekdays_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[int] | None | Unset, data)

        active_weekdays = _parse_active_weekdays(d.pop("active_weekdays", UNSET))

        def _parse_color(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        color = _parse_color(d.pop("color", UNSET))

        def _parse_conditional_bands(data: object) -> list[ConditionalBandWrite] | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                conditional_bands_type_0 = []
                _conditional_bands_type_0 = data
                for conditional_bands_type_0_item_data in _conditional_bands_type_0:
                    conditional_bands_type_0_item = ConditionalBandWrite.from_dict(conditional_bands_type_0_item_data)

                    conditional_bands_type_0.append(conditional_bands_type_0_item)

                return conditional_bands_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[ConditionalBandWrite] | None | Unset, data)

        conditional_bands = _parse_conditional_bands(d.pop("conditional_bands", UNSET))

        def _parse_conditional_styling_enabled(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        conditional_styling_enabled = _parse_conditional_styling_enabled(d.pop("conditional_styling_enabled", UNSET))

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

        def _parse_multi_select(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        multi_select = _parse_multi_select(d.pop("multi_select", UNSET))

        def _parse_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        name = _parse_name(d.pop("name", UNSET))

        def _parse_numeric_goal(data: object) -> float | None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | str | Unset, data)

        numeric_goal = _parse_numeric_goal(d.pop("numeric_goal", UNSET))

        def _parse_priority(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        priority = _parse_priority(d.pop("priority", UNSET))

        def _parse_section_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                section_id_type_0 = UUID(data)

                return section_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        section_id = _parse_section_id(d.pop("section_id", UNSET))

        def _parse_select_options(data: object) -> list[SelectOptionWrite] | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                select_options_type_0 = []
                _select_options_type_0 = data
                for select_options_type_0_item_data in _select_options_type_0:
                    select_options_type_0_item = SelectOptionWrite.from_dict(select_options_type_0_item_data)

                    select_options_type_0.append(select_options_type_0_item)

                return select_options_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[SelectOptionWrite] | None | Unset, data)

        select_options = _parse_select_options(d.pop("select_options", UNSET))

        def _parse_show_streaks(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        show_streaks = _parse_show_streaks(d.pop("show_streaks", UNSET))

        def _parse_sort_order(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        sort_order = _parse_sort_order(d.pop("sort_order", UNSET))

        def _parse_streak_gradient(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        streak_gradient = _parse_streak_gradient(d.pop("streak_gradient", UNSET))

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

        habit_patch = cls(
            active_weekdays=active_weekdays,
            color=color,
            conditional_bands=conditional_bands,
            conditional_styling_enabled=conditional_styling_enabled,
            description=description,
            goal_operator=goal_operator,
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
            unit=unit,
        )

        habit_patch.additional_properties = d
        return habit_patch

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
