import { describe, expect, it } from "vitest";
import { formatDateRange, presetDateRange } from "./dateRanges";

describe("date ranges", () => {
  it("builds inclusive day presets", () => {
    expect(presetDateRange("2026-07-27", "7d")).toEqual({
      from: "2026-07-21",
      to: "2026-07-27",
    });
    expect(presetDateRange("2026-07-27", "14d")).toEqual({
      from: "2026-07-14",
      to: "2026-07-27",
    });
  });

  it("uses calendar-aware month and year presets", () => {
    expect(presetDateRange("2026-07-27", "1m")).toEqual({
      from: "2026-06-28",
      to: "2026-07-27",
    });
    expect(presetDateRange("2026-03-31", "1m")).toEqual({
      from: "2026-03-01",
      to: "2026-03-31",
    });
    expect(presetDateRange("2026-07-27", "1y")).toEqual({
      from: "2025-07-28",
      to: "2026-07-27",
    });
  });

  it("formats a concise visible label", () => {
    expect(formatDateRange({ from: "2026-06-28", to: "2026-07-27" })).toBe(
      "Jun 28 – Jul 27, 2026",
    );
  });
});
