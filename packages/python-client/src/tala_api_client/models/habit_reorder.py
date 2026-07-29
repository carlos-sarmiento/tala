from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.habit_reorder_item import HabitReorderItem


T = TypeVar("T", bound="HabitReorder")


@_attrs_define
class HabitReorder:
    """
    Attributes:
        habits (list[HabitReorderItem]):
    """

    habits: list[HabitReorderItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        habits = []
        for habits_item_data in self.habits:
            habits_item = habits_item_data.to_dict()
            habits.append(habits_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "habits": habits,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.habit_reorder_item import HabitReorderItem

        d = dict(src_dict)
        habits = []
        _habits = d.pop("habits")
        for habits_item_data in _habits:
            habits_item = HabitReorderItem.from_dict(habits_item_data)

            habits.append(habits_item)

        habit_reorder = cls(
            habits=habits,
        )

        habit_reorder.additional_properties = d
        return habit_reorder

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
