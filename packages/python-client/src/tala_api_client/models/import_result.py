from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ImportResult")


@_attrs_define
class ImportResult:
    """
    Attributes:
        imported_charts (int):
        imported_entries (int):
        imported_habits (int):
        imported_profiles (int):
        imported_sections (int):
    """

    imported_charts: int
    imported_entries: int
    imported_habits: int
    imported_profiles: int
    imported_sections: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        imported_charts = self.imported_charts

        imported_entries = self.imported_entries

        imported_habits = self.imported_habits

        imported_profiles = self.imported_profiles

        imported_sections = self.imported_sections

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "imported_charts": imported_charts,
                "imported_entries": imported_entries,
                "imported_habits": imported_habits,
                "imported_profiles": imported_profiles,
                "imported_sections": imported_sections,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        imported_charts = d.pop("imported_charts")

        imported_entries = d.pop("imported_entries")

        imported_habits = d.pop("imported_habits")

        imported_profiles = d.pop("imported_profiles")

        imported_sections = d.pop("imported_sections")

        import_result = cls(
            imported_charts=imported_charts,
            imported_entries=imported_entries,
            imported_habits=imported_habits,
            imported_profiles=imported_profiles,
            imported_sections=imported_sections,
        )

        import_result.additional_properties = d
        return import_result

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
