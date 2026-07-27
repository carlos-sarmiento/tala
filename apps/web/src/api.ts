import type { Context, EntriesResponse, Entry, EntryPayload, Habit, Section } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";
const API_TOKEN = import.meta.env.VITE_API_TOKEN ?? "";

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly code: string,
    public readonly status: number,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      "X-Habit-Ledger-Token": API_TOKEN,
      ...init?.headers,
    },
  });
  if (!response.ok) {
    const problem = (await response.json().catch(() => null)) as
      | { detail?: string; code?: string }
      | null;
    throw new ApiError(
      problem?.detail ?? `Request failed with status ${response.status}`,
      problem?.code ?? "request_failed",
      response.status,
    );
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const api = {
  context: () => request<Context>("/api/context"),
  sections: () => request<Section[]>("/api/sections"),
  habits: () => request<Habit[]>("/api/habits"),
  entries: (from: string, to: string) =>
    request<EntriesResponse>(`/api/entries?from=${from}&to=${to}`),
  setEntry: (habitId: string, date: string, payload: EntryPayload) =>
    request<Entry>(`/api/habits/${habitId}/entries/${date}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  clearEntry: (habitId: string, date: string) =>
    request<void>(`/api/habits/${habitId}/entries/${date}`, { method: "DELETE" }),
};
