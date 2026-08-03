import type {
  ApiToken,
  ApiTokenCreated,
  ChartConfig,
  ChartInput,
  Context,
  EntriesResponse,
  Entry,
  EntryPayload,
  Habit,
  HabitInput,
  ImportResult,
  Profile,
  Section,
  Stats,
} from "./types";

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

type ValidationDetail = {
  loc?: Array<string | number>;
  msg?: string;
};

export function problemMessage(detail: unknown, fallback: string): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (!item || typeof item !== "object") return null;
        const issue = item as ValidationDetail;
        if (!issue.msg) return null;
        const field = issue.loc?.filter((part) => part !== "body").join(" → ");
        return field ? `${field}: ${issue.msg}` : issue.msg;
      })
      .filter((message): message is string => Boolean(message));
    if (messages.length) return messages.join("; ");
  }
  return fallback;
}

function headers(init?: RequestInit): HeadersInit {
  return {
    "Content-Type": "application/json",
    "X-Habit-Ledger-Token": API_TOKEN,
    ...init?.headers,
  };
}

async function rawRequest(path: string, init?: RequestInit): Promise<Response> {
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers: headers(init) });
  if (!response.ok) {
    const problem = (await response.json().catch(() => null)) as
      | { detail?: unknown; code?: string }
      | null;
    throw new ApiError(
      problemMessage(problem?.detail, `Request failed with status ${response.status}`),
      problem?.code ?? "request_failed",
      response.status,
    );
  }
  return response;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await rawRequest(path, init);
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const api = {
  context: () => request<Context>("/api/context"),
  updateProfile: (payload: Partial<Profile>) =>
    request<Profile>("/api/profile", { method: "PATCH", body: JSON.stringify(payload) }),
  apiTokens: () => request<ApiToken[]>("/api/access-tokens"),
  createApiToken: (name: string) =>
    request<ApiTokenCreated>("/api/access-tokens", {
      method: "POST",
      body: JSON.stringify({ name }),
    }),
  revokeApiToken: (id: string) =>
    request<void>(`/api/access-tokens/${id}`, { method: "DELETE" }),
  sections: () => request<Section[]>("/api/sections"),
  createSection: (payload: { name: string; sort_order?: number }) =>
    request<Section>("/api/sections", { method: "POST", body: JSON.stringify(payload) }),
  updateSection: (id: string, payload: Partial<Section>) =>
    request<Section>(`/api/sections/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  habits: (includeArchived = false) =>
    request<Habit[]>(`/api/habits${includeArchived ? "?include_archived=true" : ""}`),
  createHabit: (payload: HabitInput) =>
    request<Habit>("/api/habits", { method: "POST", body: JSON.stringify(payload) }),
  updateHabit: (id: string, payload: Partial<HabitInput>) =>
    request<Habit>(`/api/habits/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  reorderHabits: (habits: { id: string; section_id: string; sort_order: number }[]) =>
    request<Habit[]>("/api/habits/reorder", {
      method: "POST",
      body: JSON.stringify({ habits }),
    }),
  archiveHabit: (id: string) => request<Habit>(`/api/habits/${id}/archive`, { method: "POST" }),
  restoreHabit: (id: string) => request<Habit>(`/api/habits/${id}/restore`, { method: "POST" }),
  entries: (from: string, to: string) =>
    request<EntriesResponse>(`/api/entries?from=${from}&to=${to}`),
  setEntry: (habitId: string, date: string, payload: EntryPayload) =>
    request<Entry>(`/api/habits/${habitId}/entries/${date}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  clearEntry: (habitId: string, date: string) =>
    request<void>(`/api/habits/${habitId}/entries/${date}`, { method: "DELETE" }),
  stats: (from: string, to: string) => request<Stats>(`/api/stats?from=${from}&to=${to}`),
  charts: () => request<ChartConfig[]>("/api/charts"),
  createChart: (payload: ChartInput) =>
    request<ChartConfig>("/api/charts", { method: "POST", body: JSON.stringify(payload) }),
  updateChart: (id: string, payload: Partial<ChartInput>) =>
    request<ChartConfig>(`/api/charts/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  deleteChart: (id: string) => request<void>(`/api/charts/${id}`, { method: "DELETE" }),
  exportJson: () => request<Record<string, unknown>>("/api/export/json"),
  exportCsv: async () => (await rawRequest("/api/export/csv")).blob(),
  importJson: (snapshot: Record<string, unknown>) =>
    request<ImportResult>("/api/import/json", {
      method: "POST",
      body: JSON.stringify(snapshot),
    }),
};
