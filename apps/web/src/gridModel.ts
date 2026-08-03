import { weekdayIndex } from "./dates";
import { sortByOrder } from "./ordering";
import type { Entry, Habit, Profile } from "./types";

function toMinutes(value: string): number | null {
  const [hour, minute] = value.split(":").map(Number);
  if (!Number.isInteger(hour) || !Number.isInteger(minute)) return null;
  return hour * 60 + minute;
}

export type CellState =
  | "future"
  | "empty"
  | "missed"
  | "done"
  | "skip"
  | "excluded"
  | "value";

function hasValue(entry: Entry | undefined): boolean {
  return Boolean(
    entry &&
      (entry.numeric_value !== null ||
        entry.time_value !== null ||
        entry.selected_option_ids.length > 0),
  );
}

export function cellState(habit: Habit, entry: Entry | undefined, date: string, today: string): CellState {
  if (date > today) return "future";
  const scheduled = habit.active_weekdays.includes(weekdayIndex(date));
  // A completion logged on a non-scheduled day (off-schedule) still renders as
  // done/value so it's visible; the off-schedule marker is layered on via
  // isOffSchedule. A skip only means something on a scheduled day.
  if (entry?.boolean_state === "done") return "done";
  if (hasValue(entry)) return "value";
  if (!scheduled) return "excluded";
  if (entry?.boolean_state === "skip") return "skip";
  return date < today ? "missed" : "empty";
}

// True when a habit was logged on a day outside its schedule. Such entries are
// record-only: they display distinctly but never affect streaks or rates.
export function isOffSchedule(
  habit: Habit,
  entry: Entry | undefined,
  date: string,
  today: string,
): boolean {
  if (date > today) return false;
  if (habit.active_weekdays.includes(weekdayIndex(date))) return false;
  return entry?.boolean_state === "done" || hasValue(entry);
}

export function goalSatisfied(habit: Habit, entry: Entry | undefined): boolean | null {
  if (!entry || !habit.goal_operator) return null;
  if (habit.type === "numeric" && habit.numeric_goal !== null && entry.numeric_value !== null) {
    const value = Number(entry.numeric_value);
    const goal = Number(habit.numeric_goal);
    if (habit.goal_operator === "at_least") return value >= goal;
    if (habit.goal_operator === "exactly") return value === goal;
    if (habit.goal_operator === "at_most") return value <= goal;
  }
  if (habit.type === "time" && habit.time_goal !== null && entry.time_value !== null) {
    const value = toMinutes(entry.time_value);
    const goal = toMinutes(habit.time_goal);
    if (value === null || goal === null) return null;
    if (habit.goal_operator === "before") return value < goal;
    if (habit.goal_operator === "at") return value === goal;
    if (habit.goal_operator === "after") return value > goal;
  }
  return null;
}

export function conditionalColor(habit: Habit, entry: Entry | undefined): string | undefined {
  if (!habit.conditional_styling_enabled || !entry) return undefined;
  const bands = sortByOrder(habit.conditional_bands);
  if (entry.numeric_value !== null) {
    const value = Number(entry.numeric_value);
    return bands.find(
      (band) => band.upper_numeric === null || value < Number(band.upper_numeric),
    )?.color;
  }
  if (entry.time_value !== null) {
    const value = toMinutes(entry.time_value);
    if (value === null) return undefined;
    // Bounds are compared in sort_order. An overnight band set is detected only
    // when the ordered bounds actually decrease (e.g. 23:00 then 01:00); a plain
    // ascending daytime set is left untouched so ordinary bands classify right.
    const rawBounds = bands.map((band) =>
      band.upper_time === null ? null : toMinutes(band.upper_time),
    );
    const nonNull = rawBounds.filter((bound): bound is number => bound !== null);
    const crossesMidnight = nonNull.some((bound, index) => index > 0 && bound < nonNull[index - 1]);
    const normalizedValue = crossesMidnight && value < 12 * 60 ? value + 24 * 60 : value;
    let previous = -Infinity;
    const normalizedBounds = rawBounds.map((bound) => {
      if (bound === null) return null;
      let minutes = bound;
      if (crossesMidnight) {
        while (minutes <= previous) minutes += 24 * 60;
        previous = minutes;
      }
      return minutes;
    });
    const index = bands.findIndex(
      (_, position) =>
        normalizedBounds[position] === null || normalizedValue < (normalizedBounds[position] as number),
    );
    return index === -1 ? undefined : bands[index].color;
  }
  return undefined;
}

export function formatCellValue(habit: Habit, entry: Entry | undefined, profile: Profile): string {
  if (!entry) return "";
  if (entry.boolean_state === "done") return "✓";
  if (entry.boolean_state === "skip") return "S";
  if (entry.numeric_value !== null) {
    const value = Number(entry.numeric_value);
    return `${Number.isInteger(value) ? value : value.toFixed(1)}${habit.unit ? ` ${habit.unit}` : ""}`;
  }
  if (entry.time_value !== null) {
    const [hourText, minute] = entry.time_value.split(":");
    const hour = Number(hourText);
    if (profile.time_format === "24h") return `${hourText}:${minute}`;
    return `${hour % 12 || 12}:${minute} ${hour < 12 ? "AM" : "PM"}`;
  }
  if (entry.selected_option_ids.length > 0) {
    const labels = entry.selected_option_ids
      .map((id) => habit.select_options.find((option) => option.id === id)?.label)
      .filter(Boolean);
    return labels.length > 1 ? `${labels[0]} +${labels.length - 1}` : (labels[0] ?? "");
  }
  return "";
}
