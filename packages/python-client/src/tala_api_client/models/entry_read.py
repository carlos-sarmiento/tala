from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EntryRead")


@_attrs_define
class EntryRead:
    """
    Attributes:
        boolean_state (None | str):
        created_at (datetime.datetime):
        habit_id (UUID):
        id (UUID):
        local_date (datetime.date):
        note (None | str):
        numeric_value (None | str):
        selected_option_ids (list[UUID]):
        time_value (None | str):
        updated_at (datetime.datetime):
    """

    boolean_state: None | str
    created_at: datetime.datetime
    habit_id: UUID
    id: UUID
    local_date: datetime.date
    note: None | str
    numeric_value: None | str
    selected_option_ids: list[UUID]
    time_value: None | str
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        boolean_state: None | str
        boolean_state = self.boolean_state

        created_at = self.created_at.isoformat()

        habit_id = str(self.habit_id)

        id = str(self.id)

        local_date = self.local_date.isoformat()

        note: None | str
        note = self.note

        numeric_value: None | str
        numeric_value = self.numeric_value

        selected_option_ids = []
        for selected_option_ids_item_data in self.selected_option_ids:
            selected_option_ids_item = str(selected_option_ids_item_data)
            selected_option_ids.append(selected_option_ids_item)

        time_value: None | str
        time_value = self.time_value

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "boolean_state": boolean_state,
                "created_at": created_at,
                "habit_id": habit_id,
                "id": id,
                "local_date": local_date,
                "note": note,
                "numeric_value": numeric_value,
                "selected_option_ids": selected_option_ids,
                "time_value": time_value,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_boolean_state(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        boolean_state = _parse_boolean_state(d.pop("boolean_state"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        habit_id = UUID(d.pop("habit_id"))

        id = UUID(d.pop("id"))

        local_date = datetime.date.fromisoformat(d.pop("local_date"))

        def _parse_note(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        note = _parse_note(d.pop("note"))

        def _parse_numeric_value(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        numeric_value = _parse_numeric_value(d.pop("numeric_value"))

        selected_option_ids = []
        _selected_option_ids = d.pop("selected_option_ids")
        for selected_option_ids_item_data in _selected_option_ids:
            selected_option_ids_item = UUID(selected_option_ids_item_data)

            selected_option_ids.append(selected_option_ids_item)

        def _parse_time_value(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        time_value = _parse_time_value(d.pop("time_value"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        entry_read = cls(
            boolean_state=boolean_state,
            created_at=created_at,
            habit_id=habit_id,
            id=id,
            local_date=local_date,
            note=note,
            numeric_value=numeric_value,
            selected_option_ids=selected_option_ids,
            time_value=time_value,
            updated_at=updated_at,
        )

        entry_read.additional_properties = d
        return entry_read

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
