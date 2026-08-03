from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import TalaConfigEntry
from .coordinator import TalaDataUpdateCoordinator
from .entity import (
    TalaHabitEntity,
    TalaServiceEntity,
    entries_by_habit,
    entry_is_logged,
    stats_by_habit,
)

STATUS_OPTIONS = ["not_scheduled", "pending", "logged", "skipped"]
PERFECT_DAY_OPTIONS = ["not_applicable", "incomplete", "complete"]


def scheduled_habits(data: dict[str, Any]) -> list[dict[str, Any]]:
    weekday = date.fromisoformat(data["context"]["today"]).weekday()
    return [habit for habit in data["habits"] if weekday in habit["active_weekdays"]]


def selected_labels(habit: dict[str, Any], entry: dict[str, Any] | None) -> list[str]:
    if entry is None:
        return []
    labels = {option["id"]: option["label"] for option in habit["select_options"]}
    return [labels[option_id] for option_id in entry["selected_option_ids"] if option_id in labels]


def today_goal_result(stats: dict[str, Any] | None, today: str) -> bool | None:
    if stats is None:
        return None
    point = next((item for item in stats["points"] if item["date"] == today), None)
    return point["goal_met"] if point else None


class TalaTodayProgressSensor(TalaServiceEntity, SensorEntity):
    _attr_name = "Today progress"
    _attr_icon = "mdi:progress-check"
    _attr_native_unit_of_measurement = "%"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: TalaDataUpdateCoordinator) -> None:
        super().__init__(coordinator)
        profile_id = coordinator.data["context"]["profile"]["id"]
        self._attr_unique_id = f"{profile_id}_today_progress"

    @property
    def native_value(self) -> int:
        scheduled = scheduled_habits(self.coordinator.data)
        entries = entries_by_habit(self.coordinator.data)
        logged = sum(entry_is_logged(entries.get(habit["id"])) for habit in scheduled)
        skipped = sum(
            entries.get(habit["id"], {}).get("boolean_state") == "skip" for habit in scheduled
        )
        return round((logged + skipped) * 100 / len(scheduled)) if scheduled else 100

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        scheduled = scheduled_habits(self.coordinator.data)
        entries = entries_by_habit(self.coordinator.data)
        logged = sum(entry_is_logged(entries.get(habit["id"])) for habit in scheduled)
        skipped = sum(
            entries.get(habit["id"], {}).get("boolean_state") == "skip" for habit in scheduled
        )
        return {
            "local_date": self.coordinator.data["context"]["today"],
            "scheduled": len(scheduled),
            "logged": logged,
            "skipped": skipped,
            "remaining": len(scheduled) - logged - skipped,
        }


class TalaRemainingHabitsSensor(TalaServiceEntity, SensorEntity):
    _attr_name = "Remaining habits"
    _attr_icon = "mdi:clipboard-list-outline"

    def __init__(self, coordinator: TalaDataUpdateCoordinator) -> None:
        super().__init__(coordinator)
        profile_id = coordinator.data["context"]["profile"]["id"]
        self._attr_unique_id = f"{profile_id}_remaining_habits"

    @property
    def native_value(self) -> int:
        scheduled = scheduled_habits(self.coordinator.data)
        entries = entries_by_habit(self.coordinator.data)
        accounted = sum(
            entry_is_logged(entries.get(habit["id"]))
            or entries.get(habit["id"], {}).get("boolean_state") == "skip"
            for habit in scheduled
        )
        return len(scheduled) - accounted


class TalaPerfectDaySensor(TalaServiceEntity, SensorEntity):
    _attr_name = "Perfect day"
    _attr_icon = "mdi:star-circle-outline"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = PERFECT_DAY_OPTIONS

    def __init__(self, coordinator: TalaDataUpdateCoordinator) -> None:
        super().__init__(coordinator)
        profile_id = coordinator.data["context"]["profile"]["id"]
        self._attr_unique_id = f"{profile_id}_perfect_day"

    @property
    def native_value(self) -> str:
        data = self.coordinator.data
        today = data["context"]["today"]
        entries = entries_by_habit(data)
        stats = stats_by_habit(data)
        priority = [habit for habit in scheduled_habits(data) if habit["priority"]]
        if not priority:
            return "not_applicable"
        complete = all(
            entry_is_logged(entries.get(habit["id"]))
            and today_goal_result(stats.get(habit["id"]), today) is not False
            for habit in priority
        )
        return "complete" if complete else "incomplete"


class TalaHabitStatusSensor(TalaHabitEntity, SensorEntity):
    _attr_name = "Today status"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = STATUS_OPTIONS

    def __init__(self, coordinator: TalaDataUpdateCoordinator, habit_id: str) -> None:
        super().__init__(coordinator, habit_id)
        self._attr_unique_id = f"{habit_id}_today_status"

    @property
    def native_value(self) -> str:
        habit = self.habit
        if habit is None:
            return "not_scheduled"
        today = date.fromisoformat(self.coordinator.data["context"]["today"])
        if today.weekday() not in habit["active_weekdays"]:
            return "not_scheduled"
        if self.entry and self.entry["boolean_state"] == "skip":
            return "skipped"
        return "logged" if entry_is_logged(self.entry) else "pending"

    @property
    def icon(self) -> str:
        return {
            "not_scheduled": "mdi:calendar-remove-outline",
            "pending": "mdi:checkbox-blank-circle-outline",
            "logged": "mdi:check-circle-outline",
            "skipped": "mdi:skip-next-circle-outline",
        }[self.native_value]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attributes = super().extra_state_attributes
        attributes.update(
            {
                "entity_role": "status",
                "note": self.entry.get("note") if self.entry else None,
                "goal_met": today_goal_result(
                    self.stats, self.coordinator.data["context"]["today"]
                ),
            }
        )
        return attributes


class TalaHabitValueSensor(TalaHabitEntity, SensorEntity):
    _attr_name = "Today value"

    def __init__(self, coordinator: TalaDataUpdateCoordinator, habit_id: str) -> None:
        super().__init__(coordinator, habit_id)
        self._attr_unique_id = f"{habit_id}_today_value"

    @property
    def native_value(self) -> Decimal | str | None:
        habit = self.habit
        entry = self.entry
        if habit is None or entry is None or entry["boolean_state"] == "skip":
            return None
        if habit["type"] == "numeric":
            value = entry["numeric_value"]
            return Decimal(value) if value is not None else None
        if habit["type"] == "time":
            return entry["time_value"]
        if habit["type"] == "select":
            return ", ".join(selected_labels(habit, entry))[:255] or None
        return None

    @property
    def native_unit_of_measurement(self) -> str | None:
        habit = self.habit
        return habit["unit"] if habit and habit["type"] == "numeric" else None

    @property
    def icon(self) -> str:
        habit_type = self.habit["type"] if self.habit else "numeric"
        return {
            "numeric": "mdi:counter",
            "time": "mdi:clock-outline",
            "select": "mdi:format-list-bulleted",
        }.get(habit_type, "mdi:counter")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attributes = super().extra_state_attributes
        if self.habit and self.habit["type"] == "select":
            attributes["selected_options"] = selected_labels(self.habit, self.entry)
        return attributes


class TalaTrackingRateSensor(TalaHabitEntity, SensorEntity):
    _attr_icon = "mdi:chart-donut"
    _attr_native_unit_of_measurement = "%"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: TalaDataUpdateCoordinator, habit_id: str) -> None:
        super().__init__(coordinator, habit_id)
        self._attr_unique_id = f"{habit_id}_tracking_rate"

    @property
    def name(self) -> str:
        return f"{self.coordinator.stats_days}-day tracking rate"

    @property
    def native_value(self) -> int | None:
        return self.stats["tracking_rate"] if self.stats else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attributes = super().extra_state_attributes
        if self.stats:
            attributes.update(
                {
                    "tracked_days": self.stats["tracked_days"],
                    "possible_days": self.stats["possible_days"],
                    "window_days": self.coordinator.stats_days,
                }
            )
        return attributes


class TalaGoalRateSensor(TalaHabitEntity, SensorEntity):
    _attr_icon = "mdi:target"
    _attr_native_unit_of_measurement = "%"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: TalaDataUpdateCoordinator, habit_id: str) -> None:
        super().__init__(coordinator, habit_id)
        self._attr_unique_id = f"{habit_id}_goal_rate"

    @property
    def name(self) -> str:
        return f"{self.coordinator.stats_days}-day goal rate"

    @property
    def native_value(self) -> int | None:
        return self.stats["goal_rate"] if self.stats else None


class TalaAverageSensor(TalaHabitEntity, SensorEntity):
    _attr_icon = "mdi:chart-bell-curve-cumulative"
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: TalaDataUpdateCoordinator, habit_id: str) -> None:
        super().__init__(coordinator, habit_id)
        self._attr_unique_id = f"{habit_id}_average"

    @property
    def name(self) -> str:
        return f"{self.coordinator.stats_days}-day average"

    @property
    def native_value(self) -> Decimal | None:
        if self.stats is None or self.stats["average"] is None:
            return None
        return Decimal(self.stats["average"])

    @property
    def native_unit_of_measurement(self) -> str | None:
        return self.habit["unit"] if self.habit else None


def habit_entities(
    coordinator: TalaDataUpdateCoordinator, habit: dict[str, Any]
) -> list[SensorEntity]:
    habit_id = habit["id"]
    entities: list[SensorEntity] = [
        TalaHabitStatusSensor(coordinator, habit_id),
        TalaTrackingRateSensor(coordinator, habit_id),
    ]
    if habit["type"] != "boolean":
        entities.append(TalaHabitValueSensor(coordinator, habit_id))
    if habit["goal_operator"] is not None:
        entities.append(TalaGoalRateSensor(coordinator, habit_id))
    if habit["type"] == "numeric":
        entities.append(TalaAverageSensor(coordinator, habit_id))
    return entities


async def async_setup_entry(
    _hass: HomeAssistant,
    entry: TalaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data.coordinator
    known_habit_ids: set[str] = set()

    async_add_entities(
        [
            TalaTodayProgressSensor(coordinator),
            TalaRemainingHabitsSensor(coordinator),
            TalaPerfectDaySensor(coordinator),
        ]
    )

    @callback
    def add_new_habit_entities() -> None:
        """Add entities for habits first observed after config-entry setup."""
        new_habits = [
            habit for habit in coordinator.data["habits"] if habit["id"] not in known_habit_ids
        ]
        if not new_habits:
            return
        async_add_entities(
            [entity for habit in new_habits for entity in habit_entities(coordinator, habit)]
        )
        known_habit_ids.update(habit["id"] for habit in new_habits)

    # Run once for the first snapshot, then after every changed coordinator snapshot.
    # This keeps Home Assistant synchronized when Tala habits are created later.
    add_new_habit_entities()
    entry.async_on_unload(coordinator.async_add_listener(add_new_habit_entities))
