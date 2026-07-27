export function addDays(isoDate: string, amount: number): string {
  const [year, month, day] = isoDate.split("-").map(Number);
  const value = new Date(Date.UTC(year, month - 1, day));
  value.setUTCDate(value.getUTCDate() + amount);
  return value.toISOString().slice(0, 10);
}

export function dateRange(from: string, to: string): string[] {
  const result: string[] = [];
  for (let cursor = from; cursor <= to; cursor = addDays(cursor, 1)) result.push(cursor);
  return result;
}

export function weekdayIndex(isoDate: string): number {
  const day = new Date(`${isoDate}T12:00:00Z`).getUTCDay();
  return (day + 6) % 7;
}

export function isWeekend(isoDate: string): boolean {
  return weekdayIndex(isoDate) >= 5;
}

export function formatDateHeader(isoDate: string): { weekday: string; day: string } {
  const value = new Date(`${isoDate}T12:00:00Z`);
  return {
    weekday: new Intl.DateTimeFormat("en", { weekday: "short", timeZone: "UTC" }).format(value),
    day: new Intl.DateTimeFormat("en", { month: "short", day: "numeric", timeZone: "UTC" }).format(value),
  };
}
