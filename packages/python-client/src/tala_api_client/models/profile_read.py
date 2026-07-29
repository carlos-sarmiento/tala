from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ProfileRead")


@_attrs_define
class ProfileRead:
    """
    Attributes:
        id (UUID):
        theme (str):
        time_format (str):
        timezone (str):
        week_start (str):
    """

    id: UUID
    theme: str
    time_format: str
    timezone: str
    week_start: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        theme = self.theme

        time_format = self.time_format

        timezone = self.timezone

        week_start = self.week_start

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "theme": theme,
                "time_format": time_format,
                "timezone": timezone,
                "week_start": week_start,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        theme = d.pop("theme")

        time_format = d.pop("time_format")

        timezone = d.pop("timezone")

        week_start = d.pop("week_start")

        profile_read = cls(
            id=id,
            theme=theme,
            time_format=time_format,
            timezone=timezone,
            week_start=week_start,
        )

        profile_read.additional_properties = d
        return profile_read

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
