from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.context_read import ContextRead
    from ..models.entry_read import EntryRead
    from ..models.habit_read import HabitRead
    from ..models.stats_read import StatsRead


T = TypeVar("T", bound="HomeAssistantSnapshotRead")


@_attrs_define
class HomeAssistantSnapshotRead:
    """
    Attributes:
        context (ContextRead):
        entries (list[EntryRead]):
        habits (list[HabitRead]):
        stats (StatsRead):
        stats_days (int):
    """

    context: ContextRead
    entries: list[EntryRead]
    habits: list[HabitRead]
    stats: StatsRead
    stats_days: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        context = self.context.to_dict()

        entries = []
        for entries_item_data in self.entries:
            entries_item = entries_item_data.to_dict()
            entries.append(entries_item)

        habits = []
        for habits_item_data in self.habits:
            habits_item = habits_item_data.to_dict()
            habits.append(habits_item)

        stats = self.stats.to_dict()

        stats_days = self.stats_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "context": context,
                "entries": entries,
                "habits": habits,
                "stats": stats,
                "stats_days": stats_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.context_read import ContextRead
        from ..models.entry_read import EntryRead
        from ..models.habit_read import HabitRead
        from ..models.stats_read import StatsRead

        d = dict(src_dict)
        context = ContextRead.from_dict(d.pop("context"))

        entries = []
        _entries = d.pop("entries")
        for entries_item_data in _entries:
            entries_item = EntryRead.from_dict(entries_item_data)

            entries.append(entries_item)

        habits = []
        _habits = d.pop("habits")
        for habits_item_data in _habits:
            habits_item = HabitRead.from_dict(habits_item_data)

            habits.append(habits_item)

        stats = StatsRead.from_dict(d.pop("stats"))

        stats_days = d.pop("stats_days")

        home_assistant_snapshot_read = cls(
            context=context,
            entries=entries,
            habits=habits,
            stats=stats,
            stats_days=stats_days,
        )

        home_assistant_snapshot_read.additional_properties = d
        return home_assistant_snapshot_read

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
