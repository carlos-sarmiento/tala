import { useQuery } from "@tanstack/react-query";
import { useVirtualizer } from "@tanstack/react-virtual";
import { useCallback, useLayoutEffect, useMemo, useRef, useState } from "react";
import { api } from "./api";
import { addDays, dateRange, formatDateHeader, isWeekend } from "./dates";
import { DateRangePicker } from "./DateRangePicker";
import { useDateRange } from "./dateRanges";
import { EntryCell } from "./EntryCell";
import { sortByOrder } from "./ordering";
import type { Entry, EntryPayload, Habit, HabitStats, Orientation, Profile, Section } from "./types";
import { useEntriesRange, type CellFlags } from "./useEntriesRange";

interface ColumnMetrics {
  cell: number;
  label: number;
  streak: number;
  dateColumn: number;
}

const DEFAULT_METRICS: ColumnMetrics = { cell: 72, label: 180, streak: 80, dateColumn: 140 };

// Resolve the pixel width of the grid's CSS-variable-sized columns so the column
// virtualizer can window them. Measured from a hidden probe and kept in sync
// with viewport changes (the widths are responsive).
function useColumnMetrics(host: HTMLDivElement | null): ColumnMetrics {
  const [metrics, setMetrics] = useState(DEFAULT_METRICS);
  useLayoutEffect(() => {
    if (!host) return;
    const measure = () => {
      const read = (width: string) => {
        const probe = document.createElement("div");
        probe.style.cssText = `position:absolute;visibility:hidden;height:0;width:${width}`;
        host.appendChild(probe);
        const value = probe.getBoundingClientRect().width;
        probe.remove();
        return value;
      };
      const next: ColumnMetrics = {
        cell: read("var(--cell-width)") || DEFAULT_METRICS.cell,
        label: read("var(--label-width)"),
        streak: read("var(--streak-width)"),
        dateColumn: read("var(--date-column-width)"),
      };
      setMetrics((prev) =>
        prev.cell === next.cell &&
        prev.label === next.label &&
        prev.streak === next.streak &&
        prev.dateColumn === next.dateColumn
          ? prev
          : next,
      );
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(host);
    return () => observer.disconnect();
  }, [host]);
  return metrics;
}

type SectionRef = Pick<Section, "id" | "name">;

// Group habits under their section, appending an "Other" bucket for habits whose
// section isn't in the list (mirrors TodayPage) so nothing silently disappears.
function groupHabits(habits: Habit[], sections: SectionRef[]): { section: SectionRef; habits: Habit[] }[] {
  const sectionIds = new Set(sections.map((section) => section.id));
  const groups = sections.map((section) => ({
    section,
    habits: habits.filter((habit) => habit.section_id === section.id),
  }));
  const orphans = habits.filter((habit) => !sectionIds.has(habit.section_id));
  if (orphans.length) groups.push({ section: { id: "other", name: "Other" }, habits: orphans });
  return groups;
}

export function GridPage({ orientation }: { orientation: Orientation }) {
  // Track the scroll element in state (not just a ref) so the column virtualizer
  // re-measures once it mounts — a bare ref doesn't re-trigger a render.
  const [scrollEl, setScrollEl] = useState<HTMLDivElement | null>(null);
  const setScrollRef = useCallback((node: HTMLDivElement | null) => setScrollEl(node), []);
  const metrics = useColumnMetrics(scrollEl);
  const contextQuery = useQuery({ queryKey: ["context"], queryFn: api.context });
  const sectionsQuery = useQuery({ queryKey: ["sections"], queryFn: api.sections });
  const habitsQuery = useQuery({ queryKey: ["habits"], queryFn: () => api.habits() });
  const today = contextQuery.data?.today;
  const dateRangeState = useDateRange(today, "1m", "tala-ledger-date-range");
  const from = dateRangeState.range?.from;
  const to = dateRangeState.range?.to;
  const statsFrom = today ? addDays(today, -364) : undefined;
  const { entriesQuery, entriesByCell, cellFlags, saveEntry } = useEntriesRange(from, to);
  const statsQuery = useQuery({
    queryKey: ["stats", statsFrom, today],
    queryFn: () => api.stats(statsFrom!, today!),
    enabled: Boolean(statsFrom && today),
  });

  const dates = useMemo(() => (from && to ? dateRange(from, to) : []), [from, to]);
  const habits = useMemo(() => sortByOrder(habitsQuery.data ?? []), [habitsQuery.data]);
  const sections = useMemo(() => sortByOrder(sectionsQuery.data ?? []), [sectionsQuery.data]);

  // First paint no longer waits on the year-long stats fetch (only the streak
  // column needs it); render as soon as the grid data is ready.
  if (
    contextQuery.isPending || sectionsQuery.isPending || habitsQuery.isPending ||
    entriesQuery.isPending
  ) {
    return <div className="loading-panel" role="status">Loading Tala…</div>;
  }
  const failure = contextQuery.error ?? sectionsQuery.error ?? habitsQuery.error ?? entriesQuery.error;
  if (failure || !contextQuery.data || !today || !dateRangeState.range) {
    return <div className="error-panel" role="alert">{failure instanceof Error ? failure.message : "Unable to load Tala"}</div>;
  }

  const pageTitle = orientation === "timeline" ? "Timeline" : "Overview";
  const sharedProps = {
    scrollEl,
    metrics,
    habits,
    sections,
    today,
    entriesByCell,
    flags: cellFlags,
    profile: contextQuery.data.profile,
    stats: statsQuery.data?.habits ?? [],
    statsPending: statsQuery.isPending,
    onSave: saveEntry,
  };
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
      <div className={`grid-surface ${orientation}`} ref={setScrollRef}>
        {orientation === "timeline" ? (
          <TimelineGrid {...sharedProps} dates={dates} />
        ) : (
          <OverviewGrid {...sharedProps} dates={[...dates].reverse()} />
        )}
      </div>
      <div className="grid-legend" aria-label="Cell state legend">
        <span><i className="legend-done" />Done/value</span><span>· Missed</span><span>S Skip</span><span>⊘ Excluded</span><span>↑ Goal met</span>
      </div>
    </section>
  );
}

type GridProps = {
  scrollEl: HTMLDivElement | null;
  metrics: ColumnMetrics;
  habits: Habit[];
  sections: SectionRef[];
  dates: string[];
  today: string;
  entriesByCell: Map<string, Entry>;
  flags: Record<string, CellFlags>;
  profile: Profile;
  stats: HabitStats[];
  statsPending: boolean;
  onSave: (habit: Habit, date: string, payload: EntryPayload | null) => Promise<void>;
};

function streakCell(habit: Habit, stats: HabitStats[], statsPending: boolean) {
  if (!habit.show_streaks) return "—";
  if (statsPending) return "…";
  return stats.find((item) => item.habit_id === habit.id)?.tracking_current_streak ?? 0;
}

function TimelineGrid({ scrollEl, metrics, habits, sections, dates, today, entriesByCell, flags, profile, stats, statsPending, onSave }: GridProps) {
  const columnVirtualizer = useVirtualizer({
    count: dates.length,
    horizontal: true,
    getScrollElement: () => scrollEl,
    estimateSize: () => metrics.cell,
    paddingStart: metrics.label,
    paddingEnd: metrics.streak,
    overscan: 6,
  });
  const virtualColumns = columnVirtualizer.getVirtualItems();

  // The latest day sits on the right; start scrolled to it (replaces the old RTL
  // trick, which fought the virtualizer's scroll math).
  const scrolledFor = useRef<string>(undefined);
  const scrollKey = `${dates[0]}:${dates[dates.length - 1]}:${metrics.cell}:${metrics.label}`;
  useLayoutEffect(() => {
    if (!scrollEl || !dates.length) return;
    if (scrolledFor.current === scrollKey) return;
    scrolledFor.current = scrollKey;
    scrollEl.scrollLeft = scrollEl.scrollWidth;
  }, [scrollKey, scrollEl, dates.length]);

  const groups = groupHabits(habits, sections);
  let gridRow = 1;
  const streakColumn = dates.length + 2;
  const rows = groups.flatMap(({ section, habits: sectionHabits }, groupIndex) => {
    const sectionRow = gridRow + 1;
    gridRow = sectionRow;
    const sectionNode = (
      <div key={`section-${section.id}-${groupIndex}`} className="section-row" role="presentation" style={{ gridColumn: "1 / -1", gridRow: sectionRow }}>{section.name}</div>
    );
    const habitRows = sectionHabits.map((habit) => {
      const rowNumber = gridRow + 1;
      gridRow = rowNumber;
      const navRow = rowNumber - 2;
      return (
        <div key={`row-${habit.id}`} className="grid-row" role="row">
          <div className="habit-label sticky-left" role="rowheader" style={{ gridColumn: 1, gridRow: rowNumber }}><i style={{ background: habit.color }} /><span>{habit.name}<small>{habit.unit ?? habit.type}</small></span></div>
          {virtualColumns.map((column) => {
            const date = dates[column.index];
            const key = `${habit.id}:${date}`;
            return <EntryCell key={key} habit={habit} entry={entriesByCell.get(key)} date={date} today={today} profile={profile} row={navRow} column={column.index} pending={Boolean(flags[key]?.pending)} error={flags[key]?.error} style={{ gridColumn: column.index + 2, gridRow: rowNumber }} onSave={(payload) => onSave(habit, date, payload)} />;
          })}
          <div className="streak-cell" role="gridcell" aria-label={`${habit.name} tracking streak`} style={{ gridColumn: streakColumn, gridRow: rowNumber }}>
            {streakCell(habit, stats, statsPending)}
          </div>
        </div>
      );
    });
    return [sectionNode, ...habitRows];
  });

  return (
    <div className="timeline-table" role="grid" aria-label="Timeline habit grid" aria-rowcount={gridRow} style={{ gridTemplateColumns: `var(--label-width) repeat(${dates.length}, var(--cell-width)) var(--streak-width)` }}>
      <div className="grid-row" role="row">
        <div className="grid-corner sticky-top sticky-left" role="columnheader" style={{ gridColumn: 1, gridRow: 1 }}>Habit</div>
        {virtualColumns.map((column) => {
          const date = dates[column.index];
          const label = formatDateHeader(date);
          return <div key={date} role="columnheader" data-date={date} data-today={date === today || undefined} className={`date-header sticky-top${date === today ? " is-today" : ""}${isWeekend(date) ? " is-weekend" : ""}`} style={{ gridColumn: column.index + 2, gridRow: 1 }}><span>{label.weekday}</span><strong>{label.day}</strong></div>;
        })}
        <div className="streak-header sticky-top" role="columnheader" style={{ gridColumn: streakColumn, gridRow: 1 }}>Streak</div>
      </div>
      {rows}
    </div>
  );
}

function OverviewGrid({ scrollEl, metrics, habits, sections, dates, today, entriesByCell, flags, profile, onSave }: GridProps) {
  const sectionName = new Map(sections.map((section) => [section.id, section.name]));
  const columnVirtualizer = useVirtualizer({
    count: habits.length,
    horizontal: true,
    getScrollElement: () => scrollEl,
    estimateSize: () => metrics.cell,
    paddingStart: metrics.dateColumn,
    paddingEnd: 0,
    overscan: 6,
  });
  const virtualColumns = columnVirtualizer.getVirtualItems();

  return (
    <div className="overview-table" role="grid" aria-label="Overview day grid" aria-rowcount={dates.length + 1} style={{ gridTemplateColumns: `var(--date-column-width) repeat(${habits.length}, var(--cell-width))` }}>
      <div className="grid-row" role="row">
        <div className="grid-corner sticky-top sticky-left" role="columnheader" style={{ gridColumn: 1, gridRow: 1 }}>Date</div>
        {virtualColumns.map((column) => {
          const habit = habits[column.index];
          return <div key={habit.id} className="habit-header sticky-top" role="columnheader" style={{ gridColumn: column.index + 2, gridRow: 1 }}><small>{sectionName.get(habit.section_id)}</small><span><i style={{ background: habit.color }} />{habit.name}</span></div>;
        })}
      </div>
      {dates.map((date, row) => {
        const label = formatDateHeader(date);
        const rowNumber = row + 2;
        return (
          <div key={`row-${date}`} className="grid-row" role="row">
            <div role="rowheader" data-date={date} className={`overview-date sticky-left${date === today ? " is-today" : ""}${isWeekend(date) ? " is-weekend" : ""}`} style={{ gridColumn: 1, gridRow: rowNumber }}><strong>{date === today ? "Today" : label.weekday}</strong><span>{label.day}</span></div>
            {virtualColumns.map((column) => {
              const habit = habits[column.index];
              const key = `${habit.id}:${date}`;
              return <EntryCell key={key} habit={habit} entry={entriesByCell.get(key)} date={date} today={today} profile={profile} row={row} column={column.index} pending={Boolean(flags[key]?.pending)} error={flags[key]?.error} style={{ gridColumn: column.index + 2, gridRow: rowNumber }} onSave={(payload) => onSave(habit, date, payload)} />;
            })}
          </div>
        );
      })}
    </div>
  );
}
