from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chart_create_range_kind import ChartCreateRangeKind
from ..models.chart_create_type import ChartCreateType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.chart_create_config import ChartCreateConfig


T = TypeVar("T", bound="ChartCreate")


@_attrs_define
class ChartCreate:
    """
    Attributes:
        name (str):
        type_ (ChartCreateType):
        config (ChartCreateConfig | Unset):
        range_kind (ChartCreateRangeKind | Unset):  Default: ChartCreateRangeKind.VALUE_1.
        sort_order (int | Unset):  Default: 0.
    """

    name: str
    type_: ChartCreateType
    config: ChartCreateConfig | Unset = UNSET
    range_kind: ChartCreateRangeKind | Unset = ChartCreateRangeKind.VALUE_1
    sort_order: int | Unset = 0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_ = self.type_.value

        config: dict[str, Any] | Unset = UNSET
        if not isinstance(self.config, Unset):
            config = self.config.to_dict()

        range_kind: str | Unset = UNSET
        if not isinstance(self.range_kind, Unset):
            range_kind = self.range_kind.value

        sort_order = self.sort_order

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "type": type_,
            }
        )
        if config is not UNSET:
            field_dict["config"] = config
        if range_kind is not UNSET:
            field_dict["range_kind"] = range_kind
        if sort_order is not UNSET:
            field_dict["sort_order"] = sort_order

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chart_create_config import ChartCreateConfig

        d = dict(src_dict)
        name = d.pop("name")

        type_ = ChartCreateType(d.pop("type"))

        _config = d.pop("config", UNSET)
        config: ChartCreateConfig | Unset
        if isinstance(_config, Unset):
            config = UNSET
        else:
            config = ChartCreateConfig.from_dict(_config)

        _range_kind = d.pop("range_kind", UNSET)
        range_kind: ChartCreateRangeKind | Unset
        if isinstance(_range_kind, Unset):
            range_kind = UNSET
        else:
            range_kind = ChartCreateRangeKind(_range_kind)

        sort_order = d.pop("sort_order", UNSET)

        chart_create = cls(
            name=name,
            type_=type_,
            config=config,
            range_kind=range_kind,
            sort_order=sort_order,
        )

        chart_create.additional_properties = d
        return chart_create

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
