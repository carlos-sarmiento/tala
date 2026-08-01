import { useQuery } from "@tanstack/react-query";
import { api } from "./api";
import { weekdayIndex } from "./dates";
import { EntryCell } from "./EntryCell";
import { cellState } from "./gridModel";
import type { Entry, Habit, Profile, Section } from "./types";
import { useEntriesRange } from "./useEntriesRange";

function formatToday(isoDate: string): string {
  return new Intl.DateTimeFormat("en", {
    weekday: "long",
    month: "long",
    day: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${isoDate}T12:00:00Z`));
}

function formatTime(value: string, profile: Profile): string {
  const [hourText, minute] = value.split(":");
  const hour = Number(hourText);
  if (profile.time_format === "24h") return `${hourText}:${minute}`;
  return `${hour % 12 || 12}:${minute} ${hour < 12 ? "AM" : "PM"}`;
}

function habitDetail(habit: Habit, profile: Profile): string {
  const typeLabel = {
    boolean: "Yes / no",
    numeric: habit.unit ?? "Number",
    time: "Time of day",
    select: habit.multi_select ? "Choose one or more" : "Choose one",
  }[habit.type];
  const operator = {
    at_least: "At least",
    exactly: "Exactly",
    at_most: "At most",
    before: "Before",
    at: "At",
    after: "After",
  }[habit.goal_operator ?? ""];
  if (habit.numeric_goal !== null && operator) {
    return `${typeLabel} · ${operator} ${habit.numeric_goal}${habit.unit ? ` ${habit.unit}` : ""}`;
  }
  if (habit.time_goal !== null && operator) {
    return `${typeLabel} · ${operator} ${formatTime(habit.time_goal, profile)}`;
  }
  return typeLabel;
}

function isAccountedFor(habit: Habit, entry: Entry | undefined, today: string): boolean {
  return ["done", "value", "skip"].includes(cellState(habit, entry, today, today));
}

function isTracked(habit: Habit, entry: Entry | undefined, today: string): boolean {
  return ["done", "value"].includes(cellState(habit, entry, today, today));
}

type TodayGroup = { section: Pick<Section, "id" | "name">; habits: Habit[] };

export function TodayPage() {
  const contextQuery = useQuery({ queryKey: ["context"], queryFn: api.context });
  const sectionsQuery = useQuery({ queryKey: ["sections"], queryFn: api.sections });
  const habitsQuery = useQuery({ queryKey: ["habits"], queryFn: () => api.habits() });
  const today = contextQuery.data?.today;
  const { entriesQuery, entriesByCell, cellFlags, saveEntry } = useEntriesRange(today, today);

  if (contextQuery.isPending || sectionsQuery.isPending || habitsQuery.isPending || entriesQuery.isPending) {
    return <div className="loading-panel" role="status">Loading today…</div>;
  }
  const failure = contextQuery.error ?? sectionsQuery.error ?? habitsQuery.error ?? entriesQuery.error;
  if (failure || !contextQuery.data || !today) {
    return <div className="error-panel" role="alert">{failure instanceof Error ? failure.message : "Unable to load today"}</div>;
  }

  const weekday = weekdayIndex(today);
  const activeHabits = (habitsQuery.data ?? [])
    .filter((habit) => habit.active_weekdays.includes(weekday))
    .sort((left, right) => left.sort_order - right.sort_order);
  const sections = [...(sectionsQuery.data ?? [])].sort((left, right) => left.sort_order - right.sort_order);
  const sectionIds = new Set(sections.map((section) => section.id));
  const groups: TodayGroup[] = sections
    .map((section) => ({ section, habits: activeHabits.filter((habit) => habit.section_id === section.id) }))
    .filter((group) => group.habits.length > 0);
  const ungrouped = activeHabits.filter((habit) => !sectionIds.has(habit.section_id));
  if (ungrouped.length) groups.push({ section: { id: "other", name: "Other" }, habits: ungrouped });

  const entryFor = (habit: Habit) => entriesByCell.get(`${habit.id}:${today}`);
  const tracked = activeHabits.filter((habit) => isTracked(habit, entryFor(habit), today)).length;
  const skipped = activeHabits.filter(
    (habit) => cellState(habit, entryFor(habit), today, today) === "skip",
  ).length;
  const accounted = activeHabits.filter((habit) => isAccountedFor(habit, entryFor(habit), today)).length;
  const remaining = activeHabits.length - accounted;
  const progress = activeHabits.length ? Math.round((accounted / activeHabits.length) * 100) : 100;
  const rowByHabit = new Map(activeHabits.map((habit, index) => [habit.id, index]));

  return (
    <section className="today-page" aria-labelledby="today-title">
      <div className="today-heading">
        <div>
          <p className="eyebrow">{formatToday(today)}</p>
          <h1 id="today-title">Today</h1>
          <p>Only habits scheduled for today are shown.</p>
        </div>
        <div className="today-date-mark" aria-hidden="true">{today.slice(-2)}</div>
      </div>

      <div className="today-summary" aria-label={`${accounted} of ${activeHabits.length} habits accounted for`}>
        <div className="today-summary-copy">
          <div><strong>{accounted}/{activeHabits.length}</strong><span>accounted for</span></div>
          <div className="today-summary-facts">
            <span><b>{tracked}</b> logged</span>
            <span><b>{skipped}</b> skipped</span>
            <span><b>{remaining}</b> left</span>
          </div>
        </div>
        <div
          className="today-progress"
          role="progressbar"
          aria-label="Today's habits accounted for"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={progress}
        >
          <i style={{ width: `${progress}%` }} />
        </div>
      </div>

      {groups.length ? (
        <div className="today-list">
          {groups.map((group) => {
            const groupAccounted = group.habits.filter((habit) => isAccountedFor(habit, entryFor(habit), today)).length;
            return (
              <section className="today-section" key={group.section.id}>
                <header>
                  <h2>{group.section.name}</h2>
                  <span>{groupAccounted}/{group.habits.length}</span>
                </header>
                <div className="today-section-list">
                  {group.habits.map((habit) => {
                    const key = `${habit.id}:${today}`;
                    return (
                      <article className="today-habit-card" data-today-habit={habit.name} key={habit.id}>
                        <div className="today-habit-copy">
                          <div><i style={{ background: habit.color }} /><strong>{habit.name}</strong>{habit.priority && <span className="today-priority">Priority</span>}</div>
                          <p>{habit.description || habitDetail(habit, contextQuery.data.profile)}</p>
                        </div>
                        <EntryCell
                          habit={habit}
                          entry={entryFor(habit)}
                          date={today}
                          today={today}
                          profile={contextQuery.data.profile}
                          row={rowByHabit.get(habit.id) ?? 0}
                          column={0}
                          pending={Boolean(cellFlags[key]?.pending)}
                          error={cellFlags[key]?.error}
                          variant="today"
                          onSave={(payload) => saveEntry(habit, today, payload)}
                        />
                      </article>
                    );
                  })}
                </div>
              </section>
            );
          })}
        </div>
      ) : (
        <div className="today-empty">
          <strong>Nothing scheduled</strong>
          <p>There are no active habits for today.</p>
        </div>
      )}
    </section>
  );
}
