export type HabitType = "boolean" | "numeric" | "time" | "select";

export interface Profile {
  id: string;
  timezone: string;
  week_start: string;
  time_format: "12h" | "24h";
  theme: string;
}

export interface Context {
  profile: Profile;
  today: string;
  capabilities: string[];
}

export interface ApiToken {
  id: string;
  name: string;
  token_prefix: string;
  created_at: string;
}

export interface ApiTokenCreated extends ApiToken {
  token: string;
}

export interface Section {
  id: string;
  name: string;
  sort_order: number;
  collapsed: boolean;
  archived_at: string | null;
}

export interface SelectOption {
  id: string;
  label: string;
  color: string;
  sort_order: number;
}

export interface ConditionalBand {
  id: string;
  color: string;
  upper_numeric: string | null;
  upper_time: string | null;
  sort_order: number;
}

export interface Habit {
  id: string;
  section_id: string;
  name: string;
  description: string | null;
  type: HabitType;
  color: string;
  sort_order: number;
  active_weekdays: number[];
  priority: boolean;
  show_streaks: boolean;
  streak_gradient: boolean;
  unit: string | null;
  numeric_goal: string | null;
  time_goal: string | null;
  goal_operator: string | null;
  multi_select: boolean;
  conditional_styling_enabled: boolean;
  archived_at: string | null;
  select_options: SelectOption[];
  conditional_bands: ConditionalBand[];
}

export interface Entry {
  id: string;
  habit_id: string;
  local_date: string;
  boolean_state: "done" | "skip" | null;
  numeric_value: string | null;
  time_value: string | null;
  note: string | null;
  selected_option_ids: string[];
  created_at: string;
  updated_at: string;
}

export interface EntriesResponse {
  from_date: string;
  to_date: string;
  entries: Entry[];
}

export interface EntryPayload {
  boolean_state?: "done" | "skip";
  numeric_value?: string;
  time_value?: string;
  selected_option_ids?: string[];
  note?: string | null;
}

export interface SelectOptionInput {
  id?: string;
  label: string;
  color: string;
  sort_order: number;
}

export interface ConditionalBandInput {
  id?: string;
  color: string;
  upper_numeric?: string | null;
  upper_time?: string | null;
  sort_order: number;
}

export interface HabitInput {
  section_id: string;
  name: string;
  description?: string | null;
  type: HabitType;
  color: string;
  sort_order?: number;
  active_weekdays: number[];
  priority: boolean;
  show_streaks: boolean;
  streak_gradient: boolean;
  unit?: string | null;
  numeric_goal?: string | null;
  time_goal?: string | null;
  goal_operator?: string | null;
  multi_select: boolean;
  conditional_styling_enabled: boolean;
  select_options: SelectOptionInput[];
  conditional_bands: ConditionalBandInput[];
}

export interface DailyPoint {
  date: string;
  tracked: boolean;
  skipped: boolean;
  excluded: boolean;
  goal_met: boolean | null;
  numeric_value: string | null;
  time_value: string | null;
}

export interface HabitStats {
  habit_id: string;
  name: string;
  type: HabitType;
  unit: string | null;
  tracking_current_streak: number;
  tracking_best_streak: number;
  goal_current_streak: number | null;
  goal_best_streak: number | null;
  tracked_days: number;
  possible_days: number;
  tracking_rate: number;
  goal_days: number | null;
  goal_possible_days: number | null;
  goal_rate: number | null;
  average: string | null;
  latest_value: string | null;
  points: DailyPoint[];
}

export interface Stats {
  from_date: string;
  to_date: string;
  total_tracked: number;
  total_possible: number;
  tracking_rate: number;
  total_goal_met: number;
  total_goal_possible: number;
  goal_rate: number;
  perfect_days: number;
  best_tracking_streak: number;
  best_tracking_streak_habit: string | null;
  habits: HabitStats[];
}

export type ChartType = "summary" | "heatmap" | "line" | "span";

export interface ChartConfig {
  id: string;
  name: string;
  type: ChartType;
  range_kind: "7d" | "30d" | "90d" | "365d" | "ytd" | "custom";
  config: { habit_ids?: string[]; [key: string]: unknown };
  sort_order: number;
  created_at: string;
  updated_at: string;
}

export interface ChartInput {
  name: string;
  type: ChartType;
  range_kind: ChartConfig["range_kind"];
  config: Record<string, unknown>;
  sort_order?: number;
}

export interface ImportResult {
  imported_profiles: number;
  imported_sections: number;
  imported_habits: number;
  imported_entries: number;
  imported_charts: number;
}

export type Orientation = "timeline" | "overview";
