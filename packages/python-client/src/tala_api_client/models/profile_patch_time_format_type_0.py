from enum import Enum


class ProfilePatchTimeFormatType0(str, Enum):
    VALUE_0 = "12h"
    VALUE_1 = "24h"

    def __str__(self) -> str:
        return str(self.value)
