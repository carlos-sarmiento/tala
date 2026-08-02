from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import TalaDataUpdateCoordinator


def habits_by_id(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {habit["id"]: habit for habit in data["habits"]}


def entries_by_habit(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {entry["habit_id"]: entry for entry in data["entries"]}


def stats_by_habit(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {stats["habit_id"]: stats for stats in data["stats"]["habits"]}


def entry_is_logged(entry: dict[str, Any] | None) -> bool:
    if entry is None or entry.get("boolean_state") == "skip":
        return False
    return bool(
        entry.get("boolean_state") == "done"
        or entry.get("numeric_value") is not None
        or entry.get("time_value") is not None
        or entry.get("selected_option_ids")
    )


class TalaEntity(CoordinatorEntity[TalaDataUpdateCoordinator]):
    _attr_has_entity_name = True

    @property
    def configuration_url(self) -> str:
        return self.coordinator.client.base_url


class TalaServiceEntity(TalaEntity):
    @property
    def device_info(self) -> DeviceInfo:
        profile = self.coordinator.data["context"]["profile"]
        return DeviceInfo(
            identifiers={(DOMAIN, f"service_{profile['id']}")},
            name="Tala",
            manufacturer="Oripoto",
            model="Habit service",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=self.configuration_url,
        )


class TalaHabitEntity(TalaEntity):
    def __init__(self, coordinator: TalaDataUpdateCoordinator, habit_id: str) -> None:
        super().__init__(coordinator, context=habit_id)
        self.habit_id = habit_id

    @property
    def habit(self) -> dict[str, Any] | None:
        return habits_by_id(self.coordinator.data).get(self.habit_id)

    @property
    def entry(self) -> dict[str, Any] | None:
        return entries_by_habit(self.coordinator.data).get(self.habit_id)

    @property
    def stats(self) -> dict[str, Any] | None:
        return stats_by_habit(self.coordinator.data).get(self.habit_id)

    @property
    def available(self) -> bool:
        return super().available and self.habit is not None

    @property
    def device_info(self) -> DeviceInfo:
        habit = self.habit
        return DeviceInfo(
            identifiers={(DOMAIN, self.habit_id)},
            name=habit["name"] if habit else self.habit_id,
            manufacturer="Oripoto",
            model=f"{habit['type'].title()} habit" if habit else "Habit",
            configuration_url=self.configuration_url,
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        habit = self.habit
        return {
            "habit_id": self.habit_id,
            "habit_type": habit["type"] if habit else None,
            "local_date": self.coordinator.data["context"]["today"],
        }
