from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.home_assistant_entry_write_boolean_state_type_0 import HomeAssistantEntryWriteBooleanStateType0
from ..types import UNSET, Unset

T = TypeVar("T", bound="HomeAssistantEntryWrite")


@_attrs_define
class HomeAssistantEntryWrite:
    """
    Attributes:
        boolean_state (HomeAssistantEntryWriteBooleanStateType0 | None | Unset):
        note (None | str | Unset):
        numeric_value (float | None | str | Unset):
        selected_option_ids (list[UUID] | None | Unset):
        time_value (None | str | Unset):
    """

    boolean_state: HomeAssistantEntryWriteBooleanStateType0 | None | Unset = UNSET
    note: None | str | Unset = UNSET
    numeric_value: float | None | str | Unset = UNSET
    selected_option_ids: list[UUID] | None | Unset = UNSET
    time_value: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        boolean_state: None | str | Unset
        if isinstance(self.boolean_state, Unset):
            boolean_state = UNSET
        elif isinstance(self.boolean_state, HomeAssistantEntryWriteBooleanStateType0):
            boolean_state = self.boolean_state.value
        else:
            boolean_state = self.boolean_state

        note: None | str | Unset
        if isinstance(self.note, Unset):
            note = UNSET
        else:
            note = self.note

        numeric_value: float | None | str | Unset
        if isinstance(self.numeric_value, Unset):
            numeric_value = UNSET
        else:
            numeric_value = self.numeric_value

        selected_option_ids: list[str] | None | Unset
        if isinstance(self.selected_option_ids, Unset):
            selected_option_ids = UNSET
        elif isinstance(self.selected_option_ids, list):
            selected_option_ids = []
            for selected_option_ids_type_0_item_data in self.selected_option_ids:
                selected_option_ids_type_0_item = str(selected_option_ids_type_0_item_data)
                selected_option_ids.append(selected_option_ids_type_0_item)

        else:
            selected_option_ids = self.selected_option_ids

        time_value: None | str | Unset
        if isinstance(self.time_value, Unset):
            time_value = UNSET
        else:
            time_value = self.time_value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if boolean_state is not UNSET:
            field_dict["boolean_state"] = boolean_state
        if note is not UNSET:
            field_dict["note"] = note
        if numeric_value is not UNSET:
            field_dict["numeric_value"] = numeric_value
        if selected_option_ids is not UNSET:
            field_dict["selected_option_ids"] = selected_option_ids
        if time_value is not UNSET:
            field_dict["time_value"] = time_value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_boolean_state(data: object) -> HomeAssistantEntryWriteBooleanStateType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                boolean_state_type_0 = HomeAssistantEntryWriteBooleanStateType0(data)

                return boolean_state_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(HomeAssistantEntryWriteBooleanStateType0 | None | Unset, data)

        boolean_state = _parse_boolean_state(d.pop("boolean_state", UNSET))

        def _parse_note(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        note = _parse_note(d.pop("note", UNSET))

        def _parse_numeric_value(data: object) -> float | None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | str | Unset, data)

        numeric_value = _parse_numeric_value(d.pop("numeric_value", UNSET))

        def _parse_selected_option_ids(data: object) -> list[UUID] | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                selected_option_ids_type_0 = []
                _selected_option_ids_type_0 = data
                for selected_option_ids_type_0_item_data in _selected_option_ids_type_0:
                    selected_option_ids_type_0_item = UUID(selected_option_ids_type_0_item_data)

                    selected_option_ids_type_0.append(selected_option_ids_type_0_item)

                return selected_option_ids_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[UUID] | None | Unset, data)

        selected_option_ids = _parse_selected_option_ids(d.pop("selected_option_ids", UNSET))

        def _parse_time_value(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        time_value = _parse_time_value(d.pop("time_value", UNSET))

        home_assistant_entry_write = cls(
            boolean_state=boolean_state,
            note=note,
            numeric_value=numeric_value,
            selected_option_ids=selected_option_ids,
            time_value=time_value,
        )

        home_assistant_entry_write.additional_properties = d
        return home_assistant_entry_write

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
