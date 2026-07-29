from enum import Enum


class ChartCreateRangeKind(str, Enum):
    CUSTOM = "custom"
    VALUE_0 = "7d"
    VALUE_1 = "30d"
    VALUE_2 = "90d"
    VALUE_3 = "365d"
    YTD = "ytd"

    def __str__(self) -> str:
        return str(self.value)
