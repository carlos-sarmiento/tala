from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.profile_patch_theme_type_0 import ProfilePatchThemeType0
from ..models.profile_patch_time_format_type_0 import ProfilePatchTimeFormatType0
from ..models.profile_patch_week_start_type_0 import ProfilePatchWeekStartType0
from ..types import UNSET, Unset

T = TypeVar("T", bound="ProfilePatch")


@_attrs_define
class ProfilePatch:
    """
    Attributes:
        theme (None | ProfilePatchThemeType0 | Unset):
        time_format (None | ProfilePatchTimeFormatType0 | Unset):
        timezone (None | str | Unset):
        week_start (None | ProfilePatchWeekStartType0 | Unset):
    """

    theme: None | ProfilePatchThemeType0 | Unset = UNSET
    time_format: None | ProfilePatchTimeFormatType0 | Unset = UNSET
    timezone: None | str | Unset = UNSET
    week_start: None | ProfilePatchWeekStartType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        theme: None | str | Unset
        if isinstance(self.theme, Unset):
            theme = UNSET
        elif isinstance(self.theme, ProfilePatchThemeType0):
            theme = self.theme.value
        else:
            theme = self.theme

        time_format: None | str | Unset
        if isinstance(self.time_format, Unset):
            time_format = UNSET
        elif isinstance(self.time_format, ProfilePatchTimeFormatType0):
            time_format = self.time_format.value
        else:
            time_format = self.time_format

        timezone: None | str | Unset
        if isinstance(self.timezone, Unset):
            timezone = UNSET
        else:
            timezone = self.timezone

        week_start: None | str | Unset
        if isinstance(self.week_start, Unset):
            week_start = UNSET
        elif isinstance(self.week_start, ProfilePatchWeekStartType0):
            week_start = self.week_start.value
        else:
            week_start = self.week_start

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if theme is not UNSET:
            field_dict["theme"] = theme
        if time_format is not UNSET:
            field_dict["time_format"] = time_format
        if timezone is not UNSET:
            field_dict["timezone"] = timezone
        if week_start is not UNSET:
            field_dict["week_start"] = week_start

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_theme(data: object) -> None | ProfilePatchThemeType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                theme_type_0 = ProfilePatchThemeType0(data)

                return theme_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ProfilePatchThemeType0 | Unset, data)

        theme = _parse_theme(d.pop("theme", UNSET))

        def _parse_time_format(data: object) -> None | ProfilePatchTimeFormatType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                time_format_type_0 = ProfilePatchTimeFormatType0(data)

                return time_format_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ProfilePatchTimeFormatType0 | Unset, data)

        time_format = _parse_time_format(d.pop("time_format", UNSET))

        def _parse_timezone(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        timezone = _parse_timezone(d.pop("timezone", UNSET))

        def _parse_week_start(data: object) -> None | ProfilePatchWeekStartType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                week_start_type_0 = ProfilePatchWeekStartType0(data)

                return week_start_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ProfilePatchWeekStartType0 | Unset, data)

        week_start = _parse_week_start(d.pop("week_start", UNSET))

        profile_patch = cls(
            theme=theme,
            time_format=time_format,
            timezone=timezone,
            week_start=week_start,
        )

        profile_patch.additional_properties = d
        return profile_patch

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
