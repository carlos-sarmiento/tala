import { useEffect, useMemo, useState } from "react";
import { addDays } from "./dates";

export type DateRangePreset = "7d" | "14d" | "1m" | "3m" | "6m" | "1y" | "custom";

export interface DateRangeSelection {
  preset: DateRangePreset;
  customFrom?: string;
  customTo?: string;
}

export interface ResolvedDateRange {
  from: string;
  to: string;
}

export const DATE_RANGE_PRESETS: Array<{ value: DateRangePreset; label: string }> = [
  { value: "7d", label: "7D" },
  { value: "14d", label: "14D" },
  { value: "1m", label: "1M" },
  { value: "3m", label: "3M" },
  { value: "6m", label: "6M" },
  { value: "1y", label: "1Y" },
  { value: "custom", label: "Custom" },
];

function addMonths(isoDate: string, amount: number): string {
  const [year, month, day] = isoDate.split("-").map(Number);
  const monthIndex = year * 12 + month - 1 + amount;
  const targetYear = Math.floor(monthIndex / 12);
  const targetMonth = ((monthIndex % 12) + 12) % 12;
  const lastDay = new Date(Date.UTC(targetYear, targetMonth + 1, 0)).getUTCDate();
  return new Date(Date.UTC(targetYear, targetMonth, Math.min(day, lastDay)))
    .toISOString()
    .slice(0, 10);
}

export function presetDateRange(today: string, preset: Exclude<DateRangePreset, "custom">): ResolvedDateRange {
  const fixedDays = preset === "7d" ? 7 : preset === "14d" ? 14 : null;
  if (fixedDays !== null) return { from: addDays(today, -(fixedDays - 1)), to: today };
  const months = preset === "1m" ? 1 : preset === "3m" ? 3 : preset === "6m" ? 6 : 12;
  return { from: addDays(addMonths(today, -months), 1), to: today };
}

function validPreset(value: unknown): value is DateRangePreset {
  return DATE_RANGE_PRESETS.some((preset) => preset.value === value);
}

function loadSelection(storageKey: string, fallback: DateRangePreset): DateRangeSelection {
  if (typeof window === "undefined") return { preset: fallback };
  try {
    const stored = JSON.parse(window.localStorage.getItem(storageKey) ?? "null") as Partial<DateRangeSelection> | null;
    if (stored && validPreset(stored.preset)) {
      return {
        preset: stored.preset,
        customFrom: typeof stored.customFrom === "string" ? stored.customFrom : undefined,
        customTo: typeof stored.customTo === "string" ? stored.customTo : undefined,
      };
    }
  } catch {
    // Ignore invalid local preferences and use the page default.
  }
  return { preset: fallback };
}

export function useDateRange(
  today: string | undefined,
  defaultPreset: DateRangePreset,
  storageKey: string,
) {
  const [selection, setSelection] = useState<DateRangeSelection>(() =>
    loadSelection(storageKey, defaultPreset),
  );

  useEffect(() => {
    window.localStorage.setItem(storageKey, JSON.stringify(selection));
  }, [selection, storageKey]);

  const range = useMemo<ResolvedDateRange | undefined>(() => {
    if (!today) return undefined;
    if (selection.preset === "custom") {
      const from = selection.customFrom ?? presetDateRange(today, "1m").from;
      const to = selection.customTo ?? today;
      return { from, to };
    }
    return presetDateRange(today, selection.preset);
  }, [selection, today]);

  return {
    selection,
    range,
    selectPreset: (preset: Exclude<DateRangePreset, "custom">) => setSelection({ preset }),
    selectCustom: (from: string, to: string) =>
      setSelection({ preset: "custom", customFrom: from, customTo: to }),
  };
}

// Inclusive maximum span for a custom range. Guards against multi-year fetches
// that would render an enormous grid (see the entries query + virtualization).
export const MAX_CUSTOM_RANGE_DAYS = 366;

function toUtc(isoDate: string): number {
  const [year, month, day] = isoDate.split("-").map(Number);
  return Date.UTC(year, month - 1, day);
}

function inclusiveDayCount(from: string, to: string): number {
  return Math.round((toUtc(to) - toUtc(from)) / 86_400_000) + 1;
}

export function validateCustomRange(
  from: string,
  to: string,
  today: string,
): string | undefined {
  if (!from || !to) return "Choose both dates.";
  if (from > to) return "Start date must be before end date.";
  if (to > today) return "End date cannot be in the future.";
  if (inclusiveDayCount(from, to) > MAX_CUSTOM_RANGE_DAYS) {
    return `Choose a range of ${MAX_CUSTOM_RANGE_DAYS} days or fewer.`;
  }
  return undefined;
}

export type ChartRangeKind = "7d" | "30d" | "90d" | "365d" | "ytd" | "custom";

// Resolve a chart's own window from its range_kind. Fixed presets end today and
// look back a fixed number of days; "ytd" runs from Jan 1 of today's year.
// "custom" has no stored dates, so it follows the dashboard's active range —
// this is the documented semantic for charts without a self-contained window.
export function resolveChartRange(
  today: string,
  rangeKind: ChartRangeKind,
  dashboardRange: ResolvedDateRange,
): ResolvedDateRange {
  switch (rangeKind) {
    case "7d":
      return { from: addDays(today, -6), to: today };
    case "30d":
      return { from: addDays(today, -29), to: today };
    case "90d":
      return { from: addDays(today, -89), to: today };
    case "365d":
      return { from: addDays(today, -364), to: today };
    case "ytd":
      return { from: `${today.slice(0, 4)}-01-01`, to: today };
    case "custom":
    default:
      return dashboardRange;
  }
}

export const CHART_RANGE_OPTIONS: Array<{ value: ChartRangeKind; label: string }> = [
  { value: "custom", label: "Dashboard range" },
  { value: "7d", label: "Last 7 days" },
  { value: "30d", label: "Last 30 days" },
  { value: "90d", label: "Last 90 days" },
  { value: "365d", label: "Last 365 days" },
  { value: "ytd", label: "Year to date" },
];

export function formatDateRange(range: ResolvedDateRange): string {
  const from = new Date(`${range.from}T12:00:00Z`);
  const to = new Date(`${range.to}T12:00:00Z`);
  const sameYear = from.getUTCFullYear() === to.getUTCFullYear();
  const fromLabel = new Intl.DateTimeFormat("en", {
    month: "short",
    day: "numeric",
    ...(sameYear ? {} : { year: "numeric" as const }),
    timeZone: "UTC",
  }).format(from);
  const toLabel = new Intl.DateTimeFormat("en", {
    month: "short",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
  }).format(to);
  return `${fromLabel} – ${toLabel}`;
}
