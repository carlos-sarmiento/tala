from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SectionRead")


@_attrs_define
class SectionRead:
    """
    Attributes:
        collapsed (bool):
        id (UUID):
        name (str):
        sort_order (int):
    """

    collapsed: bool
    id: UUID
    name: str
    sort_order: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        collapsed = self.collapsed

        id = str(self.id)

        name = self.name

        sort_order = self.sort_order

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "collapsed": collapsed,
                "id": id,
                "name": name,
                "sort_order": sort_order,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        collapsed = d.pop("collapsed")

        id = UUID(d.pop("id"))

        name = d.pop("name")

        sort_order = d.pop("sort_order")

        section_read = cls(
            collapsed=collapsed,
            id=id,
            name=name,
            sort_order=sort_order,
        )

        section_read.additional_properties = d
        return section_read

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
