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
  note?: string | null;
}

export type Orientation = "timeline" | "overview";
