// Flexible time-of-day parser for the entry editors. Accepts forgiving forms
// like "7", "730", "07:30", "7:30am", "7 am", "7.30 pm" and normalizes them to
// zero-padded 24-hour "HH:MM". Returns null when the input cannot be parsed so
// callers can reject it instead of sending garbage to the API.

function pad(value: number): string {
  return value.toString().padStart(2, "0");
}

export function parseFlexibleTime(input: string): string | null {
  const trimmed = input.trim().toLowerCase();
  if (!trimmed) return null;

  let meridiem: "am" | "pm" | null = null;
  let core = trimmed;
  const meridiemMatch = core.match(/([ap])\.?m\.?$/);
  if (meridiemMatch) {
    meridiem = meridiemMatch[1] === "a" ? "am" : "pm";
    core = core.slice(0, meridiemMatch.index).trim();
  }

  let hour: number;
  let minute: number;
  const separated = core.match(/^(\d{1,2})[:.h](\d{1,2})$/);
  if (separated) {
    hour = Number(separated[1]);
    minute = Number(separated[2]);
  } else if (/^\d+$/.test(core)) {
    if (core.length <= 2) {
      hour = Number(core);
      minute = 0;
    } else if (core.length === 3) {
      hour = Number(core.slice(0, 1));
      minute = Number(core.slice(1));
    } else if (core.length === 4) {
      hour = Number(core.slice(0, 2));
      minute = Number(core.slice(2));
    } else {
      return null;
    }
  } else {
    return null;
  }

  if (!Number.isInteger(hour) || !Number.isInteger(minute)) return null;
  if (minute < 0 || minute > 59) return null;

  if (meridiem) {
    if (hour < 1 || hour > 12) return null;
    if (meridiem === "am") hour = hour === 12 ? 0 : hour;
    else hour = hour === 12 ? 12 : hour + 12;
  } else if (hour < 0 || hour > 23) {
    return null;
  }

  return `${pad(hour)}:${pad(minute)}`;
}
