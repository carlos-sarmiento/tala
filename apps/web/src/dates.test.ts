import { describe, expect, it } from "vitest";
import { addDays, dateRange, isWeekend, weekdayIndex } from "./dates";

describe("dates", () => {
  it("adds days across month and year boundaries", () => {
    expect(addDays("2026-01-31", 1)).toBe("2026-02-01");
    expect(addDays("2026-02-28", 1)).toBe("2026-03-01");
    expect(addDays("2024-02-28", 1)).toBe("2024-02-29"); // leap year
    expect(addDays("2026-12-31", 1)).toBe("2027-01-01");
    expect(addDays("2026-03-01", -1)).toBe("2026-02-28");
    expect(addDays("2027-01-01", -1)).toBe("2026-12-31");
  });

  it("builds inclusive ranges spanning a month boundary", () => {
    expect(dateRange("2026-01-30", "2026-02-02")).toEqual([
      "2026-01-30",
      "2026-01-31",
      "2026-02-01",
      "2026-02-02",
    ]);
  });

  it("indexes weekdays Monday-first and flags weekends", () => {
    // 2026-08-03 is a Monday.
    expect(weekdayIndex("2026-08-03")).toBe(0);
    expect(weekdayIndex("2026-08-08")).toBe(5); // Saturday
    expect(weekdayIndex("2026-08-09")).toBe(6); // Sunday
    expect(isWeekend("2026-08-07")).toBe(false); // Friday
    expect(isWeekend("2026-08-08")).toBe(true);
    expect(isWeekend("2026-08-09")).toBe(true);
  });
});
