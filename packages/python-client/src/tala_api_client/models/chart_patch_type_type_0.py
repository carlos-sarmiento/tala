from enum import Enum


class ChartPatchTypeType0(str, Enum):
    HEATMAP = "heatmap"
    LINE = "line"
    SPAN = "span"
    SUMMARY = "summary"

    def __str__(self) -> str:
        return str(self.value)
