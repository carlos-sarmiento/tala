import { weekdayIndex } from "./dates";
import type { Entry, Habit, Profile } from "./types";

export type CellState =
  | "future"
  | "empty"
  | "missed"
  | "done"
  | "skip"
  | "excluded"
  | "value";

export function cellState(habit: Habit, entry: Entry | undefined, date: string, today: string): CellState {
  if (date > today) return "future";
  if (!habit.active_weekdays.includes(weekdayIndex(date))) return "excluded";
  if (entry?.boolean_state === "skip") return "skip";
  if (entry?.boolean_state === "done") return "done";
  if (entry && (entry.numeric_value !== null || entry.time_value !== null || entry.selected_option_ids.length > 0)) {
    return "value";
  }
  return date < today ? "missed" : "empty";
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
    if (habit.goal_operator === "before") return entry.time_value <= habit.time_goal;
    if (habit.goal_operator === "at") return entry.time_value === habit.time_goal;
    if (habit.goal_operator === "after") return entry.time_value >= habit.time_goal;
  }
  return null;
}

export function conditionalColor(habit: Habit, entry: Entry | undefined): string | undefined {
  if (!habit.conditional_styling_enabled || entry?.numeric_value === null || !entry) return undefined;
  const value = Number(entry.numeric_value);
  return habit.conditional_bands.find(
    (band) => band.upper_numeric === null || value < Number(band.upper_numeric),
  )?.color;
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
