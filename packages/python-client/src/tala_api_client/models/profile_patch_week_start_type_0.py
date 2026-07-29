from enum import Enum


class ProfilePatchWeekStartType0(str, Enum):
    MONDAY = "monday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"

    def __str__(self) -> str:
        return str(self.value)
