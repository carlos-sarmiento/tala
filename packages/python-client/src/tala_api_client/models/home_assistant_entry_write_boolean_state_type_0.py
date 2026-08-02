from enum import Enum


class HomeAssistantEntryWriteBooleanStateType0(str, Enum):
    DONE = "done"
    SKIP = "skip"

    def __str__(self) -> str:
        return str(self.value)
