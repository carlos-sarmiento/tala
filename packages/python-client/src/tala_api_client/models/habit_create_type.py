from enum import Enum


class HabitCreateType(str, Enum):
    BOOLEAN = "boolean"
    NUMERIC = "numeric"
    SELECT = "select"
    TIME = "time"

    def __str__(self) -> str:
        return str(self.value)
