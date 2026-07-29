from enum import Enum


class ChartCreateType(str, Enum):
    HEATMAP = "heatmap"
    LINE = "line"
    SPAN = "span"
    SUMMARY = "summary"

    def __str__(self) -> str:
        return str(self.value)
