import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useRef, useState } from "react";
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
  // Last server-confirmed entry per cell, and cells with a save in flight. These
  // keep rollback anchored to the true prior server state even when two saves on
  // one cell overlap, instead of rolling back to an optimistic (pending) value.
  const confirmedRef = useRef<Map<string, Entry | undefined>>(new Map());
  const inFlightRef = useRef<Set<string>>(new Set());
  const entriesKey = useMemo(() => ["entries", from, to] as const, [from, to]);
  const entriesQuery = useQuery({
    queryKey: entriesKey,
    queryFn: () => api.entries(from!, to!),
    enabled: Boolean(from && to),
    placeholderData: keepPreviousData,
  });
  const entriesByCell = useMemo(
    () => new Map((entriesQuery.data?.entries ?? []).map((entry) => [`${entry.habit_id}:${entry.local_date}`, entry])),
    [entriesQuery.data],
  );

  async function saveEntry(habit: Habit, date: string, payload: EntryPayload | null) {
    const key = `${habit.id}:${date}`;
    const currentEntry = queryClient
      .getQueryData<EntriesResponse>(entriesKey)
      ?.entries.find((entry) => entry.habit_id === habit.id && entry.local_date === date);
    // Only refresh the confirmed snapshot when no save is already pending for
    // this cell, so an in-flight optimistic value never becomes the anchor.
    if (!inFlightRef.current.has(key)) confirmedRef.current.set(key, currentEntry);
    const rollbackTarget = confirmedRef.current.get(key);
    inFlightRef.current.add(key);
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
      confirmedRef.current.set(key, saved ?? undefined);
      inFlightRef.current.delete(key);
      queryClient.setQueryData<EntriesResponse>(entriesKey, (current) => {
        if (!current) return current;
        return replaceCellEntry(current, habit.id, date, saved ?? undefined);
      });
      setCellFlags((flags) => {
        if (!(key in flags)) return flags;
        const rest = { ...flags };
        delete rest[key];
        return rest;
      });
      void queryClient.invalidateQueries({ queryKey: ["stats"] });
    } catch (caught) {
      inFlightRef.current.delete(key);
      queryClient.setQueryData<EntriesResponse>(entriesKey, (current) => {
        if (!current) return current;
        return replaceCellEntry(current, habit.id, date, rollbackTarget);
      });
      void queryClient.invalidateQueries({ queryKey: entriesKey });
      const message = caught instanceof Error ? caught.message : "Unable to save entry";
      setCellFlags((flags) => ({ ...flags, [key]: { error: message } }));
      throw caught;
    }
  }

  return { entriesQuery, entriesByCell, cellFlags, saveEntry };
}
