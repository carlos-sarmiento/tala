from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.profile_read import ProfileRead


T = TypeVar("T", bound="ContextRead")


@_attrs_define
class ContextRead:
    """
    Attributes:
        capabilities (list[str]):
        profile (ProfileRead):
        today (datetime.date):
    """

    capabilities: list[str]
    profile: ProfileRead
    today: datetime.date
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        capabilities = self.capabilities

        profile = self.profile.to_dict()

        today = self.today.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "capabilities": capabilities,
                "profile": profile,
                "today": today,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.profile_read import ProfileRead

        d = dict(src_dict)
        capabilities = cast(list[str], d.pop("capabilities"))

        profile = ProfileRead.from_dict(d.pop("profile"))

        today = datetime.date.fromisoformat(d.pop("today"))

        context_read = cls(
            capabilities=capabilities,
            profile=profile,
            today=today,
        )

        context_read.additional_properties = d
        return context_read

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
