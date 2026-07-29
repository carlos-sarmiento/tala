from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chart_patch_range_kind_type_0 import ChartPatchRangeKindType0
from ..models.chart_patch_type_type_0 import ChartPatchTypeType0
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.chart_patch_config_type_0 import ChartPatchConfigType0


T = TypeVar("T", bound="ChartPatch")


@_attrs_define
class ChartPatch:
    """
    Attributes:
        config (ChartPatchConfigType0 | None | Unset):
        name (None | str | Unset):
        range_kind (ChartPatchRangeKindType0 | None | Unset):
        sort_order (int | None | Unset):
        type_ (ChartPatchTypeType0 | None | Unset):
    """

    config: ChartPatchConfigType0 | None | Unset = UNSET
    name: None | str | Unset = UNSET
    range_kind: ChartPatchRangeKindType0 | None | Unset = UNSET
    sort_order: int | None | Unset = UNSET
    type_: ChartPatchTypeType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.chart_patch_config_type_0 import ChartPatchConfigType0

        config: dict[str, Any] | None | Unset
        if isinstance(self.config, Unset):
            config = UNSET
        elif isinstance(self.config, ChartPatchConfigType0):
            config = self.config.to_dict()
        else:
            config = self.config

        name: None | str | Unset
        if isinstance(self.name, Unset):
            name = UNSET
        else:
            name = self.name

        range_kind: None | str | Unset
        if isinstance(self.range_kind, Unset):
            range_kind = UNSET
        elif isinstance(self.range_kind, ChartPatchRangeKindType0):
            range_kind = self.range_kind.value
        else:
            range_kind = self.range_kind

        sort_order: int | None | Unset
        if isinstance(self.sort_order, Unset):
            sort_order = UNSET
        else:
            sort_order = self.sort_order

        type_: None | str | Unset
        if isinstance(self.type_, Unset):
            type_ = UNSET
        elif isinstance(self.type_, ChartPatchTypeType0):
            type_ = self.type_.value
        else:
            type_ = self.type_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if config is not UNSET:
            field_dict["config"] = config
        if name is not UNSET:
            field_dict["name"] = name
        if range_kind is not UNSET:
            field_dict["range_kind"] = range_kind
        if sort_order is not UNSET:
            field_dict["sort_order"] = sort_order
        if type_ is not UNSET:
            field_dict["type"] = type_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chart_patch_config_type_0 import ChartPatchConfigType0

        d = dict(src_dict)

        def _parse_config(data: object) -> ChartPatchConfigType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                config_type_0 = ChartPatchConfigType0.from_dict(data)

                return config_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ChartPatchConfigType0 | None | Unset, data)

        config = _parse_config(d.pop("config", UNSET))

        def _parse_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        name = _parse_name(d.pop("name", UNSET))

        def _parse_range_kind(data: object) -> ChartPatchRangeKindType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                range_kind_type_0 = ChartPatchRangeKindType0(data)

                return range_kind_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ChartPatchRangeKindType0 | None | Unset, data)

        range_kind = _parse_range_kind(d.pop("range_kind", UNSET))

        def _parse_sort_order(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        sort_order = _parse_sort_order(d.pop("sort_order", UNSET))

        def _parse_type_(data: object) -> ChartPatchTypeType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                type_type_0 = ChartPatchTypeType0(data)

                return type_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ChartPatchTypeType0 | None | Unset, data)

        type_ = _parse_type_(d.pop("type", UNSET))

        chart_patch = cls(
            config=config,
            name=name,
            range_kind=range_kind,
            sort_order=sort_order,
            type_=type_,
        )

        chart_patch.additional_properties = d
        return chart_patch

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
