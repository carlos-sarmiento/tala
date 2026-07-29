from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DailyPointRead")


@_attrs_define
class DailyPointRead:
    """
    Attributes:
        date (datetime.date):
        excluded (bool):
        goal_met (bool | None):
        skipped (bool):
        tracked (bool):
        numeric_value (None | str | Unset):
        time_value (None | str | Unset):
    """

    date: datetime.date
    excluded: bool
    goal_met: bool | None
    skipped: bool
    tracked: bool
    numeric_value: None | str | Unset = UNSET
    time_value: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        date = self.date.isoformat()

        excluded = self.excluded

        goal_met: bool | None
        goal_met = self.goal_met

        skipped = self.skipped

        tracked = self.tracked

        numeric_value: None | str | Unset
        if isinstance(self.numeric_value, Unset):
            numeric_value = UNSET
        else:
            numeric_value = self.numeric_value

        time_value: None | str | Unset
        if isinstance(self.time_value, Unset):
            time_value = UNSET
        else:
            time_value = self.time_value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "date": date,
                "excluded": excluded,
                "goal_met": goal_met,
                "skipped": skipped,
                "tracked": tracked,
            }
        )
        if numeric_value is not UNSET:
            field_dict["numeric_value"] = numeric_value
        if time_value is not UNSET:
            field_dict["time_value"] = time_value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        date = datetime.date.fromisoformat(d.pop("date"))

        excluded = d.pop("excluded")

        def _parse_goal_met(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        goal_met = _parse_goal_met(d.pop("goal_met"))

        skipped = d.pop("skipped")

        tracked = d.pop("tracked")

        def _parse_numeric_value(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        numeric_value = _parse_numeric_value(d.pop("numeric_value", UNSET))

        def _parse_time_value(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        time_value = _parse_time_value(d.pop("time_value", UNSET))

        daily_point_read = cls(
            date=date,
            excluded=excluded,
            goal_met=goal_met,
            skipped=skipped,
            tracked=tracked,
            numeric_value=numeric_value,
            time_value=time_value,
        )

        daily_point_read.additional_properties = d
        return daily_point_read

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
