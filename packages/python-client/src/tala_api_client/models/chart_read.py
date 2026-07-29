from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.chart_read_config import ChartReadConfig


T = TypeVar("T", bound="ChartRead")


@_attrs_define
class ChartRead:
    """
    Attributes:
        config (ChartReadConfig):
        created_at (datetime.datetime):
        id (UUID):
        name (str):
        range_kind (str):
        sort_order (int):
        type_ (str):
        updated_at (datetime.datetime):
    """

    config: ChartReadConfig
    created_at: datetime.datetime
    id: UUID
    name: str
    range_kind: str
    sort_order: int
    type_: str
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        config = self.config.to_dict()

        created_at = self.created_at.isoformat()

        id = str(self.id)

        name = self.name

        range_kind = self.range_kind

        sort_order = self.sort_order

        type_ = self.type_

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "config": config,
                "created_at": created_at,
                "id": id,
                "name": name,
                "range_kind": range_kind,
                "sort_order": sort_order,
                "type": type_,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chart_read_config import ChartReadConfig

        d = dict(src_dict)
        config = ChartReadConfig.from_dict(d.pop("config"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        id = UUID(d.pop("id"))

        name = d.pop("name")

        range_kind = d.pop("range_kind")

        sort_order = d.pop("sort_order")

        type_ = d.pop("type")

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        chart_read = cls(
            config=config,
            created_at=created_at,
            id=id,
            name=name,
            range_kind=range_kind,
            sort_order=sort_order,
            type_=type_,
            updated_at=updated_at,
        )

        chart_read.additional_properties = d
        return chart_read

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
