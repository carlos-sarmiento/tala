import { describe, expect, it } from "vitest";
import { cellState, conditionalColor, formatCellValue, goalSatisfied, isOffSchedule } from "./gridModel";
import type { Entry, Habit, Profile } from "./types";

const profile: Profile = {
  id: "profile",
  timezone: "America/Chicago",
  week_start: "monday",
  time_format: "12h",
  theme: "light",
};

function habit(overrides: Partial<Habit> = {}): Habit {
  return {
    id: "habit",
    section_id: "section",
    name: "Water",
    description: null,
    type: "numeric",
    color: "#0d9488",
    sort_order: 0,
    active_weekdays: [0, 1, 2, 3, 4, 5, 6],
    priority: true,
    show_streaks: true,
    streak_gradient: true,
    unit: "glasses",
    numeric_goal: "8",
    time_goal: null,
    goal_operator: "at_least",
    multi_select: false,
    conditional_styling_enabled: false,
    archived_at: null,
    select_options: [],
    conditional_bands: [],
    ...overrides,
  };
}

function entry(overrides: Partial<Entry> = {}): Entry {
  return {
    id: "entry",
    habit_id: "habit",
    local_date: "2026-07-27",
    boolean_state: null,
    numeric_value: "0",
    time_value: null,
    note: null,
    selected_option_ids: [],
    created_at: "2026-07-27T12:00:00Z",
    updated_at: "2026-07-27T12:00:00Z",
    ...overrides,
  };
}

describe("grid model", () => {
  it("preserves numeric zero as a tracked value", () => {
    const record = entry();
    expect(cellState(habit(), record, record.local_date, record.local_date)).toBe("value");
    expect(formatCellValue(habit(), record, profile)).toBe("0 glasses");
  });

  it("distinguishes excluded, missed, and future days", () => {
    const weekdaysOnly = habit({ active_weekdays: [0, 1, 2, 3, 4] });
    expect(cellState(weekdaysOnly, undefined, "2026-07-25", "2026-07-27")).toBe("excluded");
    expect(cellState(weekdaysOnly, undefined, "2026-07-24", "2026-07-27")).toBe("missed");
    expect(cellState(weekdaysOnly, undefined, "2026-07-28", "2026-07-27")).toBe("future");
  });

  it("surfaces off-schedule completions and marks them", () => {
    // 2026-07-25 is a Saturday — off-schedule for a Mon-Fri habit.
    const weekdaysOnly = habit({ active_weekdays: [0, 1, 2, 3, 4] });
    const done = entry({
      local_date: "2026-07-25",
      boolean_state: "done",
      numeric_value: null,
    });

    // A done logged off-schedule renders as done (not hidden as excluded) and is
    // flagged off-schedule; an empty off-schedule day stays excluded.
    expect(cellState(weekdaysOnly, done, "2026-07-25", "2026-07-27")).toBe("done");
    expect(isOffSchedule(weekdaysOnly, done, "2026-07-25", "2026-07-27")).toBe(true);
    expect(isOffSchedule(weekdaysOnly, undefined, "2026-07-25", "2026-07-27")).toBe(false);

    // A scheduled done is not off-schedule; a skip off-schedule is meaningless.
    const scheduledDone = entry({ local_date: "2026-07-24", boolean_state: "done", numeric_value: null });
    expect(isOffSchedule(weekdaysOnly, scheduledDone, "2026-07-24", "2026-07-27")).toBe(false);
    const offScheduleSkip = entry({ local_date: "2026-07-25", boolean_state: "skip", numeric_value: null });
    expect(cellState(weekdaysOnly, offScheduleSkip, "2026-07-25", "2026-07-27")).toBe("excluded");
  });

  it("evaluates goals and conditional bands", () => {
    const styled = habit({
      conditional_styling_enabled: true,
      conditional_bands: [
        { id: "low", color: "#fee2e2", upper_numeric: "5", upper_time: null, sort_order: 0 },
        { id: "high", color: "#dcfce7", upper_numeric: null, upper_time: null, sort_order: 1 },
      ],
    });
    expect(goalSatisfied(styled, entry({ numeric_value: "8" }))).toBe(true);
    expect(goalSatisfied(styled, entry({ numeric_value: "7" }))).toBe(false);
    expect(conditionalColor(styled, entry({ numeric_value: "4" }))).toBe("#fee2e2");
    expect(conditionalColor(styled, entry({ numeric_value: "8" }))).toBe("#dcfce7");
  });

  it("formats time values using the profile preference", () => {
    const wake = habit({ type: "time", unit: null, numeric_goal: null, time_goal: "07:00", goal_operator: "before" });
    const record = entry({ numeric_value: null, time_value: "06:30" });
    expect(formatCellValue(wake, record, profile)).toBe("6:30 AM");
    expect(goalSatisfied(wake, record)).toBe(true);
    expect(goalSatisfied(wake, entry({ numeric_value: null, time_value: "07:00" }))).toBe(false);
  });

  it("classifies ordinary daytime time bands without a false midnight shift", () => {
    const daytime = habit({
      type: "time",
      unit: null,
      numeric_goal: null,
      time_goal: null,
      goal_operator: null,
      conditional_styling_enabled: true,
      conditional_bands: [
        { id: "morning", color: "#dcfce7", upper_numeric: null, upper_time: "09:00", sort_order: 0 },
        { id: "midday", color: "#fef9c3", upper_numeric: null, upper_time: "12:00", sort_order: 1 },
        { id: "afternoon", color: "#fed7aa", upper_numeric: null, upper_time: "18:00", sort_order: 2 },
        { id: "evening", color: "#fee2e2", upper_numeric: null, upper_time: null, sort_order: 3 },
      ],
    });
    expect(conditionalColor(daytime, entry({ numeric_value: null, time_value: "08:00" }))).toBe("#dcfce7");
    expect(conditionalColor(daytime, entry({ numeric_value: null, time_value: "13:00" }))).toBe("#fed7aa");
    expect(conditionalColor(daytime, entry({ numeric_value: null, time_value: "20:00" }))).toBe("#fee2e2");
  });

  it("sorts bands by sort_order before matching", () => {
    const unordered = habit({
      type: "numeric",
      conditional_styling_enabled: true,
      conditional_bands: [
        { id: "high", color: "#dcfce7", upper_numeric: null, upper_time: null, sort_order: 1 },
        { id: "low", color: "#fee2e2", upper_numeric: "5", upper_time: null, sort_order: 0 },
      ],
    });
    expect(conditionalColor(unordered, entry({ numeric_value: "3" }))).toBe("#fee2e2");
    expect(conditionalColor(unordered, entry({ numeric_value: "9" }))).toBe("#dcfce7");
  });

  it("compares time goals by minutes, not string order", () => {
    const wake = habit({ type: "time", unit: null, numeric_goal: null, time_goal: "9:30", goal_operator: "before" });
    // String comparison would rate 10:00 < 9:30 (because "1" < "9"); minutes do not.
    expect(goalSatisfied(wake, entry({ numeric_value: null, time_value: "10:00" }))).toBe(false);
    expect(goalSatisfied(wake, entry({ numeric_value: null, time_value: "09:15" }))).toBe(true);
  });

  it("orders post-midnight time bands after evening values", () => {
    const windDown = habit({
      type: "time",
      unit: null,
      numeric_goal: null,
      time_goal: "22:30",
      goal_operator: "before",
      conditional_styling_enabled: true,
      conditional_bands: [
        { id: "early", color: "#dcfce7", upper_numeric: null, upper_time: "23:00", sort_order: 0 },
        { id: "late", color: "#fef3c7", upper_numeric: null, upper_time: "01:00", sort_order: 1 },
        { id: "very-late", color: "#fee2e2", upper_numeric: null, upper_time: null, sort_order: 2 },
      ],
    });

    expect(conditionalColor(windDown, entry({ numeric_value: null, time_value: "22:30" }))).toBe("#dcfce7");
    expect(conditionalColor(windDown, entry({ numeric_value: null, time_value: "00:30" }))).toBe("#fef3c7");
    expect(conditionalColor(windDown, entry({ numeric_value: null, time_value: "01:30" }))).toBe("#fee2e2");
  });
});
