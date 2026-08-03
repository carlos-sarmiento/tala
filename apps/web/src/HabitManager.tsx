import * as Dialog from "@radix-ui/react-dialog";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { api } from "./api";
import { nextSortOrder, sortByOrder } from "./ordering";
import type { Habit, HabitInput, HabitType } from "./types";

const DAYS = ["M", "T", "W", "T", "F", "S", "S"];
const COLORS = ["#16a34a", "#2563eb", "#7c3aed", "#d4a017", "#dc2626", "#0d9488"];

function blankHabit(sectionId: string, sortOrder: number): HabitInput {
  return {
    section_id: sectionId,
    name: "",
    description: "",
    type: "boolean",
    color: COLORS[0],
    sort_order: sortOrder,
    active_weekdays: [0, 1, 2, 3, 4, 5, 6],
    priority: false,
    show_streaks: true,
    streak_gradient: true,
    unit: "",
    numeric_goal: null,
    time_goal: null,
    goal_operator: null,
    multi_select: false,
    conditional_styling_enabled: false,
    select_options: [],
    conditional_bands: [],
  };
}

function fromHabit(habit: Habit): HabitInput {
  return {
    section_id: habit.section_id,
    name: habit.name,
    description: habit.description,
    type: habit.type,
    color: habit.color,
    sort_order: habit.sort_order,
    active_weekdays: habit.active_weekdays,
    priority: habit.priority,
    show_streaks: habit.show_streaks,
    streak_gradient: habit.streak_gradient,
    unit: habit.unit,
    numeric_goal: habit.numeric_goal,
    time_goal: habit.time_goal,
    goal_operator: habit.goal_operator,
    multi_select: habit.multi_select,
    conditional_styling_enabled: habit.conditional_styling_enabled,
    select_options: habit.select_options,
    conditional_bands: habit.conditional_bands,
  };
}

function optionsText(habit: HabitInput): string {
  return habit.select_options.map((option) => `${option.label} | ${option.color}`).join("\n");
}

function bandsText(habit: HabitInput): string {
  return habit.conditional_bands
    .map((band) => `${band.upper_numeric ?? band.upper_time ?? "*"} | ${band.color}`)
    .join("\n");
}

export function HabitManager({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void }) {
  const queryClient = useQueryClient();
  const sectionsQuery = useQuery({ queryKey: ["sections"], queryFn: api.sections, enabled: open });
  const habitsQuery = useQuery({ queryKey: ["habits", "all"], queryFn: () => api.habits(true), enabled: open });
  const sections = useMemo(() => sectionsQuery.data ?? [], [sectionsQuery.data]);
  const habits = useMemo(() => habitsQuery.data ?? [], [habitsQuery.data]);
  const active = useMemo(() => habits.filter((habit) => !habit.archived_at), [habits]);
  const archived = useMemo(() => habits.filter((habit) => habit.archived_at), [habits]);
  const [editingId, setEditingId] = useState<string | "new" | null>(null);
  const [draft, setDraft] = useState<HabitInput>(() => blankHabit("", 0));
  const [optionLines, setOptionLines] = useState("");
  const [bandLines, setBandLines] = useState("");
  const [sectionName, setSectionName] = useState("");
  const [renamingSectionId, setRenamingSectionId] = useState<string>();
  const [sectionDraft, setSectionDraft] = useState("");
  const [error, setError] = useState<string>();
  const [saving, setSaving] = useState(false);

  // Keep the latest habits available to the populate effect without making them
  // a dependency, so a background refetch cannot re-run it and clobber the draft.
  const habitsRef = useRef(habits);
  habitsRef.current = habits;

  useEffect(() => {
    if (!editingId || editingId === "new") return;
    const target = habitsRef.current.find((habit) => habit.id === editingId);
    if (!target) return;
    const next = fromHabit(target);
    setDraft(next);
    setOptionLines(optionsText(next));
    setBandLines(bandsText(next));
    setError(undefined);
  }, [editingId]);

  function startNewHabit() {
    const next = blankHabit(sections[0]?.id ?? "", nextSortOrder(active));
    setDraft(next);
    setOptionLines(optionsText(next));
    setBandLines(bandsText(next));
    setError(undefined);
    setEditingId("new");
  }

  async function refresh() {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["habits"] }),
      queryClient.invalidateQueries({ queryKey: ["sections"] }),
      queryClient.invalidateQueries({ queryKey: ["stats"] }),
    ]);
  }

  function parseOptions() {
    return optionLines
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean)
      .map((line, index) => {
        const [label, color = COLORS[index % COLORS.length]] = line.split("|").map((part) => part.trim());
        return { label, color, sort_order: index };
      });
  }

  function parseBands(type: HabitType) {
    return bandLines
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean)
      .map((line, index) => {
        const [bound, color = COLORS[index % COLORS.length]] = line.split("|").map((part) => part.trim());
        return {
          color,
          sort_order: index,
          upper_numeric: type === "numeric" && bound !== "*" ? bound : null,
          upper_time: type === "time" && bound !== "*" ? bound : null,
        };
      });
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError(undefined);
    const payload: HabitInput = {
      ...draft,
      unit: draft.unit || null,
      numeric_goal: draft.type === "numeric" && draft.numeric_goal ? draft.numeric_goal : null,
      time_goal: draft.type === "time" && draft.time_goal ? draft.time_goal : null,
      goal_operator:
        draft.type === "numeric" || draft.type === "time" ? draft.goal_operator || null : null,
      select_options: draft.type === "select" ? parseOptions() : [],
      conditional_bands:
        draft.type === "numeric" || draft.type === "time" ? parseBands(draft.type) : [],
    };
    try {
      if (editingId === "new") await api.createHabit(payload);
      else if (editingId) await api.updateHabit(editingId, payload);
      await refresh();
      setEditingId(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to save habit");
    } finally {
      setSaving(false);
    }
  }

  // Renumber the section's siblings 0..n-1 after moving, so reordering is safe
  // even if their sort_order values had collided (equal-value swaps are no-ops).
  async function move(habit: Habit, direction: -1 | 1) {
    const siblings = sortByOrder(active.filter((item) => item.section_id === habit.section_id));
    const index = siblings.findIndex((item) => item.id === habit.id);
    const target = index + direction;
    if (target < 0 || target >= siblings.length) return;
    [siblings[index], siblings[target]] = [siblings[target], siblings[index]];
    const orderById = new Map(siblings.map((item, position) => [item.id, position]));
    const reordered = active.map((item) => ({
      id: item.id,
      section_id: item.section_id,
      sort_order: orderById.get(item.id) ?? item.sort_order,
    }));
    try {
      await api.reorderHabits(reordered);
      await refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to reorder habits");
    }
  }

  async function addSection() {
    if (!sectionName.trim()) return;
    try {
      await api.createSection({ name: sectionName.trim(), sort_order: nextSortOrder(sections) });
      setSectionName("");
      await refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to add section");
    }
  }

  async function renameSection(sectionId: string) {
    if (!sectionDraft.trim()) return;
    await api.updateSection(sectionId, { name: sectionDraft.trim() });
    setRenamingSectionId(undefined);
    setSectionDraft("");
    await refresh();
  }

  // Renumber all sections 0..n-1 after moving so ordering stays collision-safe;
  // only PATCH the ones whose value actually changed.
  async function moveSection(sectionId: string, direction: -1 | 1) {
    const ordered = sortByOrder(sections);
    const index = ordered.findIndex((section) => section.id === sectionId);
    const target = index + direction;
    if (index < 0 || target < 0 || target >= ordered.length) return;
    [ordered[index], ordered[target]] = [ordered[target], ordered[index]];
    try {
      await Promise.all(
        ordered
          .map((section, position) =>
            section.sort_order === position
              ? null
              : api.updateSection(section.id, { sort_order: position }),
          )
          .filter((request) => request !== null),
      );
      await refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to reorder sections");
    }
  }

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="modal-overlay" />
        <Dialog.Content className="manager-modal" aria-describedby={undefined}>
          <header className="modal-header">
            <div><p className="eyebrow">Configuration</p><Dialog.Title>Habits & sections</Dialog.Title></div>
            <Dialog.Close className="icon-button" aria-label="Close habit manager">×</Dialog.Close>
          </header>
          {editingId ? (
            <form className="habit-form" onSubmit={submit}>
              <button type="button" className="back-button" onClick={() => setEditingId(null)}>← All habits</button>
              <div className="form-grid">
                <label className="form-field"><span>Name</span><input required value={draft.name} onChange={(event) => setDraft({ ...draft, name: event.target.value })} /></label>
                <label className="form-field"><span>Type</span><select disabled={editingId !== "new"} value={draft.type} onChange={(event) => setDraft({ ...draft, type: event.target.value as HabitType })}><option value="boolean">Yes / No</option><option value="numeric">Numeric</option><option value="time">Time of day</option><option value="select">Select</option></select></label>
                <label className="form-field"><span>Section</span><select required value={draft.section_id} onChange={(event) => setDraft({ ...draft, section_id: event.target.value })}>{sections.map((section) => <option key={section.id} value={section.id}>{section.name}</option>)}</select></label>
                <label className="form-field"><span>Color</span><input type="color" value={draft.color} onChange={(event) => setDraft({ ...draft, color: event.target.value })} /></label>
              </div>
              <label className="form-field"><span>Description</span><textarea rows={2} value={draft.description ?? ""} onChange={(event) => setDraft({ ...draft, description: event.target.value })} /></label>
              {(draft.type === "numeric" || draft.type === "time") && <div className="form-grid">
                <label className="form-field"><span>{draft.type === "numeric" ? "Unit" : "Goal time"}</span><input type={draft.type === "time" ? "time" : "text"} step={draft.type === "time" ? 60 : undefined} value={draft.type === "numeric" ? draft.unit ?? "" : draft.time_goal ?? ""} onChange={(event) => setDraft(draft.type === "numeric" ? { ...draft, unit: event.target.value } : { ...draft, time_goal: event.target.value })} /></label>
                {draft.type === "numeric" && <label className="form-field"><span>Goal value</span><input inputMode="decimal" value={draft.numeric_goal ?? ""} onChange={(event) => setDraft({ ...draft, numeric_goal: event.target.value })} /></label>}
                <label className="form-field"><span>Goal rule</span><select value={draft.goal_operator ?? ""} onChange={(event) => setDraft({ ...draft, goal_operator: event.target.value || null })}><option value="">Observation only</option>{draft.type === "numeric" ? <><option value="at_least">At least</option><option value="exactly">Exactly</option><option value="at_most">At most</option></> : <><option value="before">Before</option><option value="at">At</option><option value="after">After</option></>}</select></label>
              </div>}
              {draft.type === "select" && <><label className="check-field"><input type="checkbox" checked={draft.multi_select} onChange={(event) => setDraft({ ...draft, multi_select: event.target.checked })} />Allow multiple choices</label><label className="form-field"><span>Options — one per line as Label | #color</span><textarea required rows={5} value={optionLines} onChange={(event) => setOptionLines(event.target.value)} /></label></>}
              {(draft.type === "numeric" || draft.type === "time") && <><label className="check-field"><input type="checkbox" checked={draft.conditional_styling_enabled} onChange={(event) => setDraft({ ...draft, conditional_styling_enabled: event.target.checked })} />Color cells by value</label>{draft.conditional_styling_enabled && <label className="form-field"><span>Bands — upper bound | #color; use * for final band</span><textarea rows={4} value={bandLines} onChange={(event) => setBandLines(event.target.value)} /></label>}</>}
              <fieldset className="weekday-field"><legend>Active weekdays</legend>{DAYS.map((label, day) => <label key={`${label}-${day}`}><input type="checkbox" checked={draft.active_weekdays.includes(day)} onChange={() => setDraft({ ...draft, active_weekdays: draft.active_weekdays.includes(day) ? draft.active_weekdays.filter((item) => item !== day) : [...draft.active_weekdays, day].sort() })} />{label}</label>)}</fieldset>
              <div className="form-grid"><label className="check-field"><input type="checkbox" checked={draft.priority} onChange={(event) => setDraft({ ...draft, priority: event.target.checked })} />Counts toward perfect days</label><label className="check-field"><input type="checkbox" checked={draft.show_streaks} onChange={(event) => setDraft({ ...draft, show_streaks: event.target.checked })} />Show streaks</label></div>
              {error && <p className="form-error" role="alert">{error}</p>}
              <div className="modal-actions"><button type="button" className="secondary-button" onClick={() => setEditingId(null)}>Cancel</button><button type="submit" className="primary-button" disabled={saving}>{saving ? "Saving…" : "Save habit"}</button></div>
            </form>
          ) : (
            <div className="manager-body">
              {error && <p className="form-error" role="alert">{error}</p>}
              <div className="manager-toolbar"><button className="primary-button" type="button" disabled={!sections.length} onClick={startNewHabit}>New habit</button><div className="inline-create"><input aria-label="New section name" placeholder="New section" value={sectionName} onChange={(event) => setSectionName(event.target.value)} /><button type="button" className="secondary-button" onClick={() => void addSection()}>Add</button></div></div>
              {sections.map((section, sectionIndex) => <section key={section.id} className="manager-section"><header className="manager-section-header">{renamingSectionId === section.id ? <div className="inline-create"><input aria-label={`Section name for ${section.name}`} value={sectionDraft} onChange={(event) => setSectionDraft(event.target.value)} onKeyDown={(event) => { if (event.key === "Enter") void renameSection(section.id); if (event.key === "Escape") setRenamingSectionId(undefined); }} /><button type="button" className="secondary-button" onClick={() => void renameSection(section.id)}>Save</button></div> : <h3>{section.name}</h3>}<div className="row-actions"><button type="button" aria-label={`Move section ${section.name} up`} disabled={sectionIndex === 0} onClick={() => void moveSection(section.id, -1)}>↑</button><button type="button" aria-label={`Move section ${section.name} down`} disabled={sectionIndex === sections.length - 1} onClick={() => void moveSection(section.id, 1)}>↓</button><button type="button" aria-label={`Rename ${section.name}`} onClick={() => { setRenamingSectionId(section.id); setSectionDraft(section.name); }}>Rename</button></div></header>{active.filter((habit) => habit.section_id === section.id).map((habit) => <div className="manager-row" key={habit.id}><i style={{ background: habit.color }} /><span><strong>{habit.name}</strong><small>{habit.type}{habit.unit ? ` · ${habit.unit}` : ""}</small></span><div className="row-actions"><button type="button" aria-label={`Move ${habit.name} up`} onClick={() => void move(habit, -1)}>↑</button><button type="button" aria-label={`Move ${habit.name} down`} onClick={() => void move(habit, 1)}>↓</button><button type="button" onClick={() => setEditingId(habit.id)}>Edit</button><button type="button" className="danger-link" onClick={async () => { await api.archiveHabit(habit.id); await refresh(); }}>Archive</button></div></div>)}</section>)}
              {archived.length > 0 && <section className="manager-section archived"><h3>Archived</h3>{archived.map((habit) => <div className="manager-row" key={habit.id}><span><strong>{habit.name}</strong><small>{habit.type}</small></span><button type="button" className="secondary-button" onClick={async () => { await api.restoreHabit(habit.id); await refresh(); }}>Restore</button></div>)}</section>}
            </div>
          )}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
