import { describe, expect, it } from "vitest";
import {
  MAX_CUSTOM_RANGE_DAYS,
  resolveChartRange,
  validateCustomRange,
} from "./dateRanges";

const today = "2026-08-03";

describe("validateCustomRange", () => {
  it("accepts a normal in-bounds range", () => {
    expect(validateCustomRange("2026-07-01", "2026-08-01", today)).toBeUndefined();
  });

  it("requires both dates", () => {
    expect(validateCustomRange("", "2026-08-01", today)).toBe("Choose both dates.");
    expect(validateCustomRange("2026-08-01", "", today)).toBe("Choose both dates.");
  });

  it("rejects reversed and future ranges", () => {
    expect(validateCustomRange("2026-08-02", "2026-08-01", today)).toMatch(/before end date/);
    expect(validateCustomRange("2026-07-01", "2026-08-04", today)).toMatch(/future/);
  });

  it("caps the span at the maximum", () => {
    // Inclusive 366-day window is allowed; one more day is rejected.
    const maxFrom = "2025-08-03"; // 366 days inclusive through 2026-08-03
    expect(validateCustomRange(maxFrom, today, today)).toBeUndefined();
    expect(validateCustomRange("2025-08-02", today, today)).toBe(
      `Choose a range of ${MAX_CUSTOM_RANGE_DAYS} days or fewer.`,
    );
  });
});

describe("resolveChartRange", () => {
  const dashboard = { from: "2026-01-01", to: today };

  it("derives fixed windows ending today", () => {
    expect(resolveChartRange(today, "7d", dashboard)).toEqual({ from: "2026-07-28", to: today });
    expect(resolveChartRange(today, "30d", dashboard)).toEqual({ from: "2026-07-05", to: today });
    expect(resolveChartRange(today, "365d", dashboard)).toEqual({ from: "2025-08-04", to: today });
  });

  it("runs year-to-date from Jan 1", () => {
    expect(resolveChartRange(today, "ytd", dashboard)).toEqual({ from: "2026-01-01", to: today });
  });

  it("follows the dashboard range for custom", () => {
    expect(resolveChartRange(today, "custom", dashboard)).toEqual(dashboard);
  });
});
