import { describe, expect, it } from "vitest";
import type { EntriesResponse, Entry } from "./types";
import { replaceCellEntry } from "./useEntriesRange";

function entry(habitId: string, value: string, id = `${habitId}-${value}`): Entry {
  return {
    id,
    habit_id: habitId,
    local_date: "2026-08-01",
    boolean_state: null,
    numeric_value: value,
    time_value: null,
    note: null,
    selected_option_ids: [],
    created_at: "2026-08-01T00:00:00Z",
    updated_at: "2026-08-01T00:00:00Z",
  };
}

function range(entries: Entry[]): EntriesResponse {
  return { from_date: "2026-08-01", to_date: "2026-08-01", entries };
}

describe("entry range cache updates", () => {
  it("rolls back only the failed cell and preserves another cell's successful update", () => {
    const previousA = entry("habit-a", "1");
    const previousB = entry("habit-b", "2");
    const optimisticA = entry("habit-a", "10", "pending-a");
    const successfulB = entry("habit-b", "20", "saved-b");

    const withOptimisticA = replaceCellEntry(range([previousA, previousB]), "habit-a", "2026-08-01", optimisticA);
    const withSuccessfulB = replaceCellEntry(withOptimisticA, "habit-b", "2026-08-01", successfulB);
    const rolledBackA = replaceCellEntry(withSuccessfulB, "habit-a", "2026-08-01", previousA);

    expect(rolledBackA.entries).toEqual([successfulB, previousA]);
  });

  it("removes a failed optimistic create without restoring the whole range", () => {
    const successfulB = entry("habit-b", "20", "saved-b");
    const optimisticA = entry("habit-a", "10", "pending-a");

    const rolledBackA = replaceCellEntry(
      range([successfulB, optimisticA]),
      "habit-a",
      "2026-08-01",
      undefined,
    );

    expect(rolledBackA.entries).toEqual([successfulB]);
  });
});
