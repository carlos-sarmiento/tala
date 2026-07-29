from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ConditionalBandRead")


@_attrs_define
class ConditionalBandRead:
    """
    Attributes:
        color (str):
        id (UUID):
        sort_order (int):
        upper_numeric (None | str):
        upper_time (None | str):
    """

    color: str
    id: UUID
    sort_order: int
    upper_numeric: None | str
    upper_time: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        color = self.color

        id = str(self.id)

        sort_order = self.sort_order

        upper_numeric: None | str
        upper_numeric = self.upper_numeric

        upper_time: None | str
        upper_time = self.upper_time

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "color": color,
                "id": id,
                "sort_order": sort_order,
                "upper_numeric": upper_numeric,
                "upper_time": upper_time,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        color = d.pop("color")

        id = UUID(d.pop("id"))

        sort_order = d.pop("sort_order")

        def _parse_upper_numeric(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        upper_numeric = _parse_upper_numeric(d.pop("upper_numeric"))

        def _parse_upper_time(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        upper_time = _parse_upper_time(d.pop("upper_time"))

        conditional_band_read = cls(
            color=color,
            id=id,
            sort_order=sort_order,
            upper_numeric=upper_numeric,
            upper_time=upper_time,
        )

        conditional_band_read.additional_properties = d
        return conditional_band_read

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
