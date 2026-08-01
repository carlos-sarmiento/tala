import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { api } from "./api";
import type { EntriesResponse, Entry, EntryPayload, Habit } from "./types";

export interface CellFlags {
  pending?: boolean;
  error?: string;
}

function optimisticEntry(habit: Habit, date: string, payload: EntryPayload): Entry {
  const now = new Date().toISOString();
  return {
    id: `pending-${habit.id}-${date}`,
    habit_id: habit.id,
    local_date: date,
    boolean_state: payload.boolean_state ?? null,
    numeric_value: payload.numeric_value ?? null,
    time_value: payload.time_value ?? null,
    note: payload.note ?? null,
    selected_option_ids: payload.selected_option_ids ?? [],
    created_at: now,
    updated_at: now,
  };
}

export function replaceCellEntry(
  current: EntriesResponse,
  habitId: string,
  date: string,
  next: Entry | undefined,
): EntriesResponse {
  const remaining = current.entries.filter(
    (entry) => !(entry.habit_id === habitId && entry.local_date === date),
  );
  return { ...current, entries: next ? [...remaining, next] : remaining };
}

export function useEntriesRange(from?: string, to?: string) {
  const queryClient = useQueryClient();
  const [cellFlags, setCellFlags] = useState<Record<string, CellFlags>>({});
  const entriesKey = useMemo(() => ["entries", from, to] as const, [from, to]);
  const entriesQuery = useQuery({
    queryKey: entriesKey,
    queryFn: () => api.entries(from!, to!),
    enabled: Boolean(from && to),
  });
  const entriesByCell = useMemo(
    () => new Map((entriesQuery.data?.entries ?? []).map((entry) => [`${entry.habit_id}:${entry.local_date}`, entry])),
    [entriesQuery.data],
  );

  async function saveEntry(habit: Habit, date: string, payload: EntryPayload | null) {
    const key = `${habit.id}:${date}`;
    const previous = queryClient.getQueryData<EntriesResponse>(entriesKey);
    const previousEntry = previous?.entries.find(
      (entry) => entry.habit_id === habit.id && entry.local_date === date,
    );
    setCellFlags((flags) => ({ ...flags, [key]: { pending: true } }));
    queryClient.setQueryData<EntriesResponse>(entriesKey, (current) => {
      if (!current) return current;
      return replaceCellEntry(
        current,
        habit.id,
        date,
        payload ? optimisticEntry(habit, date, payload) : undefined,
      );
    });
    try {
      const saved = payload
        ? await api.setEntry(habit.id, date, payload)
        : (await api.clearEntry(habit.id, date), null);
      queryClient.setQueryData<EntriesResponse>(entriesKey, (current) => {
        if (!current) return current;
        return replaceCellEntry(current, habit.id, date, saved ?? undefined);
      });
      setCellFlags((flags) => ({ ...flags, [key]: {} }));
      void queryClient.invalidateQueries({ queryKey: ["stats"] });
    } catch (caught) {
      queryClient.setQueryData<EntriesResponse>(entriesKey, (current) => {
        if (!current) return current;
        return replaceCellEntry(current, habit.id, date, previousEntry);
      });
      void queryClient.invalidateQueries({ queryKey: entriesKey });
      const message = caught instanceof Error ? caught.message : "Unable to save entry";
      setCellFlags((flags) => ({ ...flags, [key]: { error: message } }));
      throw caught;
    }
  }

  return { entriesQuery, entriesByCell, cellFlags, saveEntry };
}
