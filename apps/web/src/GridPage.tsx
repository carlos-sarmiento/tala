import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useRef, useState } from "react";
import { api } from "./api";
import { addDays, dateRange, formatDateHeader, isWeekend } from "./dates";
import { DateRangePicker } from "./DateRangePicker";
import { useDateRange } from "./dateRanges";
import { EntryCell } from "./EntryCell";
import type { EntriesResponse, Entry, EntryPayload, Habit, HabitStats, Orientation } from "./types";

interface CellFlags { pending?: boolean; error?: string }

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

export function GridPage({ orientation }: { orientation: Orientation }) {
  const queryClient = useQueryClient();
  const scrollRef = useRef<HTMLDivElement>(null);
  const [cellFlags, setCellFlags] = useState<Record<string, CellFlags>>({});
  const contextQuery = useQuery({ queryKey: ["context"], queryFn: api.context });
  const sectionsQuery = useQuery({ queryKey: ["sections"], queryFn: api.sections });
  const habitsQuery = useQuery({ queryKey: ["habits"], queryFn: () => api.habits() });
  const today = contextQuery.data?.today;
  const dateRangeState = useDateRange(today, "1m", "tala-ledger-date-range");
  const from = dateRangeState.range?.from;
  const to = dateRangeState.range?.to;
  const statsFrom = today ? addDays(today, -364) : undefined;
  const entriesKey = ["entries", from, to] as const;
  const entriesQuery = useQuery({
    queryKey: entriesKey,
    queryFn: () => api.entries(from!, to!),
    enabled: Boolean(from && to),
  });
  const statsQuery = useQuery({
    queryKey: ["stats", statsFrom, today],
    queryFn: () => api.stats(statsFrom!, today!),
    enabled: Boolean(statsFrom && today),
  });

  const dates = useMemo(() => (from && to ? dateRange(from, to) : []), [from, to]);
  const habits = habitsQuery.data ?? [];
  const sections = sectionsQuery.data ?? [];
  const entriesByCell = useMemo(
    () => new Map((entriesQuery.data?.entries ?? []).map((entry) => [`${entry.habit_id}:${entry.local_date}`, entry])),
    [entriesQuery.data],
  );

  async function saveEntry(habit: Habit, date: string, payload: EntryPayload | null) {
    const key = `${habit.id}:${date}`;
    const previous = queryClient.getQueryData<EntriesResponse>(entriesKey);
    setCellFlags((flags) => ({ ...flags, [key]: { pending: true } }));
    queryClient.setQueryData<EntriesResponse>(entriesKey, (current) => {
      if (!current) return current;
      const remaining = current.entries.filter(
        (entry) => !(entry.habit_id === habit.id && entry.local_date === date),
      );
      return { ...current, entries: payload ? [...remaining, optimisticEntry(habit, date, payload)] : remaining };
    });
    try {
      const saved = payload
        ? await api.setEntry(habit.id, date, payload)
        : (await api.clearEntry(habit.id, date), null);
      queryClient.setQueryData<EntriesResponse>(entriesKey, (current) => {
        if (!current) return current;
        const remaining = current.entries.filter(
          (entry) => !(entry.habit_id === habit.id && entry.local_date === date),
        );
        return { ...current, entries: saved ? [...remaining, saved] : remaining };
      });
      setCellFlags((flags) => ({ ...flags, [key]: {} }));
      void queryClient.invalidateQueries({ queryKey: ["stats"] });
    } catch (caught) {
      if (previous) queryClient.setQueryData(entriesKey, previous);
      const message = caught instanceof Error ? caught.message : "Unable to save entry";
      setCellFlags((flags) => ({ ...flags, [key]: { error: message } }));
      throw caught;
    }
  }

  if (
    contextQuery.isPending || sectionsQuery.isPending || habitsQuery.isPending ||
    entriesQuery.isPending || statsQuery.isPending
  ) {
    return <div className="loading-panel" role="status">Loading Tala…</div>;
  }
  const failure = contextQuery.error ?? sectionsQuery.error ?? habitsQuery.error ?? entriesQuery.error ?? statsQuery.error;
  if (failure || !contextQuery.data || !today || !dateRangeState.range) {
    return <div className="error-panel" role="alert">{failure instanceof Error ? failure.message : "Unable to load Tala"}</div>;
  }

  const pageTitle = orientation === "timeline" ? "Timeline" : "Overview";
  return (
    <section className="ledger-page" aria-labelledby="page-title">
      <div className="page-heading">
        <div><p className="eyebrow">{dates.length}-day ledger</p><h1 id="page-title">{pageTitle}</h1></div>
        <div className="page-heading-actions">
          <p className="page-hint">{orientation === "timeline" ? "Habits across days" : "Days across habits"}</p>
          <DateRangePicker
            today={today}
            selection={dateRangeState.selection}
            range={dateRangeState.range}
            onPreset={dateRangeState.selectPreset}
            onCustom={dateRangeState.selectCustom}
          />
        </div>
      </div>
      <div className={`grid-surface ${orientation}`} ref={scrollRef}>
        {orientation === "timeline" ? (
          <TimelineGrid
            habits={habits}
            sections={sections}
            dates={dates}
            today={today}
            entriesByCell={entriesByCell}
            flags={cellFlags}
            profile={contextQuery.data.profile}
            stats={statsQuery.data?.habits ?? []}
            onSave={saveEntry}
          />
        ) : (
          <OverviewGrid
            habits={habits}
            sections={sections}
            dates={[...dates].reverse()}
            today={today}
            entriesByCell={entriesByCell}
            flags={cellFlags}
            profile={contextQuery.data.profile}
            stats={statsQuery.data?.habits ?? []}
            onSave={saveEntry}
          />
        )}
      </div>
      <div className="grid-legend" aria-label="Cell state legend">
        <span><i className="legend-done" />Done/value</span><span>· Missed</span><span>S Skip</span><span>⊘ Excluded</span><span>↑ Goal met</span>
      </div>
    </section>
  );
}

type GridProps = {
  habits: Habit[];
  sections: { id: string; name: string }[];
  dates: string[];
  today: string;
  entriesByCell: Map<string, Entry>;
  flags: Record<string, CellFlags>;
  profile: ReturnType<typeof api.context> extends Promise<infer T> ? T extends { profile: infer P } ? P : never : never;
  stats: HabitStats[];
  onSave: (habit: Habit, date: string, payload: EntryPayload | null) => Promise<void>;
};

function TimelineGrid({ habits, sections, dates, today, entriesByCell, flags, profile, stats, onSave }: GridProps) {
  const sectionName = new Map(sections.map((section) => [section.id, section.name]));
  const grouped = sections.map((section) => ({ section, habits: habits.filter((habit) => habit.section_id === section.id) }));
  let rowIndex = 0;
  return (
    <div className="timeline-table" role="grid" aria-label="Timeline habit grid" style={{ gridTemplateColumns: `var(--label-width) repeat(${dates.length}, var(--cell-width)) var(--streak-width)` }}>
      <div className="grid-corner sticky-top sticky-left" role="columnheader">Habit</div>
      {dates.map((date) => {
        const label = formatDateHeader(date);
        return <div key={date} role="columnheader" data-date={date} data-today={date === today || undefined} className={`date-header sticky-top${date === today ? " is-today" : ""}${isWeekend(date) ? " is-weekend" : ""}`}><span>{label.weekday}</span><strong>{label.day}</strong></div>;
      })}
      <div className="streak-header sticky-top">Streak</div>
      {grouped.flatMap(({ section, habits: sectionHabits }) => {
        const sectionRow = <div key={`section-${section.id}`} className="section-row" style={{ gridColumn: "1 / -1" }}>{section.name}</div>;
        const rows = sectionHabits.flatMap((habit) => {
          const currentRow = rowIndex++;
          return [
            <div key={`label-${habit.id}`} className="habit-label sticky-left" role="rowheader"><i style={{ background: habit.color }} /><span>{habit.name}<small>{habit.unit ?? habit.type}</small></span></div>,
            ...dates.map((date, column) => {
              const key = `${habit.id}:${date}`;
              return <EntryCell key={key} habit={habit} entry={entriesByCell.get(key)} date={date} today={today} profile={profile} row={currentRow} column={column} pending={Boolean(flags[key]?.pending)} error={flags[key]?.error} onSave={(payload) => onSave(habit, date, payload)} />;
            }),
            <div key={`streak-${habit.id}`} className="streak-cell" aria-label={`${habit.name} tracking streak`}>
              {habit.show_streaks ? stats.find((item) => item.habit_id === habit.id)?.tracking_current_streak ?? 0 : "—"}
            </div>,
          ];
        });
        return [sectionRow, ...rows];
      })}
      {habits.filter((habit) => !sectionName.has(habit.section_id)).map(() => null)}
    </div>
  );
}

function OverviewGrid({ habits, sections, dates, today, entriesByCell, flags, profile, onSave }: GridProps) {
  const sectionName = new Map(sections.map((section) => [section.id, section.name]));
  return (
    <div className="overview-table" role="grid" aria-label="Overview day grid" style={{ gridTemplateColumns: `var(--date-column-width) repeat(${habits.length}, var(--cell-width))` }}>
      <div className="grid-corner sticky-top sticky-left" role="columnheader">Date</div>
      {habits.map((habit) => <div key={habit.id} className="habit-header sticky-top" role="columnheader"><small>{sectionName.get(habit.section_id)}</small><span><i style={{ background: habit.color }} />{habit.name}</span></div>)}
      {dates.flatMap((date, row) => {
        const label = formatDateHeader(date);
        return [
          <div key={`date-${date}`} role="rowheader" data-date={date} className={`overview-date sticky-left${date === today ? " is-today" : ""}${isWeekend(date) ? " is-weekend" : ""}`}><strong>{date === today ? "Today" : label.weekday}</strong><span>{label.day}</span></div>,
          ...habits.map((habit, column) => {
            const key = `${habit.id}:${date}`;
            return <EntryCell key={key} habit={habit} entry={entriesByCell.get(key)} date={date} today={today} profile={profile} row={row} column={column} pending={Boolean(flags[key]?.pending)} error={flags[key]?.error} onSave={(payload) => onSave(habit, date, payload)} />;
          }),
        ];
      })}
    </div>
  );
}
