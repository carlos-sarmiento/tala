from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable
from types import SimpleNamespace
from typing import Any

from custom_components.tala.sensor import async_setup_entry
from homeassistant.components.sensor import SensorEntity


def habit(habit_id: str, habit_type: str) -> dict[str, Any]:
    return {
        "id": habit_id,
        "name": habit_id.title(),
        "type": habit_type,
        "active_weekdays": list(range(7)),
        "priority": False,
        "goal_operator": None,
        "unit": "glasses" if habit_type == "numeric" else None,
        "select_options": [],
    }


class FakeCoordinator:
    def __init__(self) -> None:
        self.data = {
            "context": {
                "today": "2026-08-02",
                "profile": {"id": "profile-id"},
            },
            "habits": [habit("exercise", "boolean")],
            "entries": [],
            "stats": {"habits": []},
        }
        self.stats_days = 30
        self.client = SimpleNamespace(base_url="https://tala.example.test")
        self.last_update_success = True
        self.listeners: list[Callable[[], None]] = []

    def async_add_listener(
        self, update_callback: Callable[[], None], context: Any = None
    ) -> Callable[[], None]:
        self.listeners.append(update_callback)
        return lambda: None


class FakeEntry:
    def __init__(self, coordinator: FakeCoordinator) -> None:
        self.runtime_data = SimpleNamespace(coordinator=coordinator)
        self.unload_callbacks: list[Callable[[], None]] = []

    def async_on_unload(self, unload_callback: Callable[[], None]) -> None:
        self.unload_callbacks.append(unload_callback)


def test_habits_discovered_after_setup_receive_entities_once() -> None:
    coordinator = FakeCoordinator()
    entry = FakeEntry(coordinator)
    added: list[SensorEntity] = []

    def async_add_entities(
        entities: Iterable[SensorEntity], update_before_add: bool = False
    ) -> None:
        added.extend(entities)

    asyncio.run(async_setup_entry(None, entry, async_add_entities))

    initial_unique_ids = {entity.unique_id for entity in added}
    assert "exercise_today_status" in initial_unique_ids
    assert "exercise_tracking_rate" in initial_unique_ids
    assert len(coordinator.listeners) == 1
    assert len(entry.unload_callbacks) == 1

    coordinator.data["habits"].append(habit("water", "numeric"))
    coordinator.listeners[0]()

    updated_unique_ids = {entity.unique_id for entity in added}
    assert {
        "water_today_status",
        "water_today_value",
        "water_tracking_rate",
        "water_average",
    } <= updated_unique_ids

    entity_count = len(added)
    coordinator.listeners[0]()
    assert len(added) == entity_count
