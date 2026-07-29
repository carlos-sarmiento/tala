from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ConditionalBandWrite")


@_attrs_define
class ConditionalBandWrite:
    """
    Attributes:
        color (str):
        id (None | Unset | UUID):
        sort_order (int | Unset):  Default: 0.
        upper_numeric (float | None | str | Unset):
        upper_time (None | str | Unset):
    """

    color: str
    id: None | Unset | UUID = UNSET
    sort_order: int | Unset = 0
    upper_numeric: float | None | str | Unset = UNSET
    upper_time: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        color = self.color

        id: None | str | Unset
        if isinstance(self.id, Unset):
            id = UNSET
        elif isinstance(self.id, UUID):
            id = str(self.id)
        else:
            id = self.id

        sort_order = self.sort_order

        upper_numeric: float | None | str | Unset
        if isinstance(self.upper_numeric, Unset):
            upper_numeric = UNSET
        else:
            upper_numeric = self.upper_numeric

        upper_time: None | str | Unset
        if isinstance(self.upper_time, Unset):
            upper_time = UNSET
        else:
            upper_time = self.upper_time

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "color": color,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if sort_order is not UNSET:
            field_dict["sort_order"] = sort_order
        if upper_numeric is not UNSET:
            field_dict["upper_numeric"] = upper_numeric
        if upper_time is not UNSET:
            field_dict["upper_time"] = upper_time

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        color = d.pop("color")

        def _parse_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                id_type_0 = UUID(data)

                return id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        id = _parse_id(d.pop("id", UNSET))

        sort_order = d.pop("sort_order", UNSET)

        def _parse_upper_numeric(data: object) -> float | None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | str | Unset, data)

        upper_numeric = _parse_upper_numeric(d.pop("upper_numeric", UNSET))

        def _parse_upper_time(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        upper_time = _parse_upper_time(d.pop("upper_time", UNSET))

        conditional_band_write = cls(
            color=color,
            id=id,
            sort_order=sort_order,
            upper_numeric=upper_numeric,
            upper_time=upper_time,
        )

        conditional_band_write.additional_properties = d
        return conditional_band_write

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
