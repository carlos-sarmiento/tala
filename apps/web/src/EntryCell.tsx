import * as Dialog from "@radix-ui/react-dialog";
import {
  useEffect,
  useRef,
  useState,
  type CSSProperties,
  type KeyboardEvent,
  type MouseEvent,
  type PointerEvent,
} from "react";
import { weekdayIndex } from "./dates";
import { cellState, conditionalColor, formatCellValue, goalSatisfied, isOffSchedule } from "./gridModel";
import { parseFlexibleTime } from "./timeParse";
import type { Entry, EntryPayload, Habit, Profile } from "./types";

function isEditableTarget(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  if (target.isContentEditable) return true;
  return target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.tagName === "SELECT";
}

interface EntryCellProps {
  habit: Habit;
  entry?: Entry;
  date: string;
  today: string;
  profile: Profile;
  row: number;
  column: number;
  pending: boolean;
  error?: string;
  variant?: "grid" | "today";
  style?: CSSProperties;
  onSave: (payload: EntryPayload | null) => Promise<void>;
}
function compactViewport(): boolean {
  return typeof window !== "undefined" && window.matchMedia("(max-width: 768px)").matches;
}

export function EntryCell(props: EntryCellProps) {
  const { habit, entry, date, today, profile, row, column, pending, error, variant = "grid", style: placement, onSave } = props;
  const state = cellState(habit, entry, date, today);
  const goal = goalSatisfied(habit, entry);
  const [editing, setEditing] = useState(false);
  const [dialogMode, setDialogMode] = useState<"value" | "note" | null>(null);
  const [draft, setDraft] = useState("");
  const [timeEditorMode, setTimeEditorMode] = useState<"clock" | "text">("clock");
  const [noteDraft, setNoteDraft] = useState("");
  const [selectDraft, setSelectDraft] = useState<string[]>([]);
  const [doneDraft, setDoneDraft] = useState(false);
  const [validationError, setValidationError] = useState<string>();
  const inputRef = useRef<HTMLInputElement>(null);
  const cancelledRef = useRef(false);
  const clickTimerRef = useRef<ReturnType<typeof setTimeout>>(undefined);
  const longPressRef = useRef<ReturnType<typeof setTimeout>>(undefined);
  // Off-schedule (non-active weekday) cells are now loggable — only future
  // cells stay locked. A completion recorded off-schedule is record-only.
  const scheduled = habit.active_weekdays.includes(weekdayIndex(date));
  const offSchedule = isOffSchedule(habit, entry, date, today);
  const editable = state !== "future";
  const value = formatCellValue(habit, entry, profile);

  useEffect(() => {
    if (editing && !compactViewport()) inputRef.current?.focus();
  }, [editing]);

  useEffect(() => () => {
    clearTimeout(clickTimerRef.current);
    clearTimeout(longPressRef.current);
  }, []);

  function openDialog(mode: "value" | "note") {
    if (!editable || pending) return;
    setDialogMode(mode);
    setNoteDraft(entry?.note ?? "");
    setSelectDraft(entry?.selected_option_ids ?? []);
    setDoneDraft(entry?.boolean_state === "done");
    setDraft(entry?.numeric_value ?? entry?.time_value ?? "");
    setTimeEditorMode("clock");
    setValidationError(undefined);
  }

  function beginEditing() {
    if (!editable || pending) return;
    if (!scheduled) {
      // Off-schedule days are logged deliberately through the editor (reached by
      // double-click or long-press, never a single click), so an off-schedule
      // marker can't be created by accident.
      openDialog("value");
      return;
    }
    if (habit.type === "boolean") {
      const next =
        state === "done"
          ? { boolean_state: "skip" as const, note: entry?.note }
          : state === "skip"
            ? null
            : { boolean_state: "done" as const, note: entry?.note };
      void onSave(next).catch(() => undefined);
      return;
    }
    if (habit.type === "select" || habit.type === "time" || compactViewport()) {
      openDialog("value");
      return;
    }
    setDraft(entry?.numeric_value ?? entry?.time_value ?? "");
    setValidationError(undefined);
    cancelledRef.current = false;
    setEditing(true);
  }

  function typedPayload(note = entry?.note): EntryPayload | null {
    if (entry?.boolean_state) return { boolean_state: entry.boolean_state, note };
    if (entry?.numeric_value !== null && entry?.numeric_value !== undefined) {
      return { numeric_value: entry.numeric_value, note };
    }
    if (entry?.time_value) return { time_value: entry.time_value, note };
    if (entry?.selected_option_ids.length) {
      return { selected_option_ids: entry.selected_option_ids, note };
    }
    return note ? { note } : null;
  }

  async function commitInline() {
    const normalized = draft.trim();
    if (!normalized) {
      await onSave(null);
      setEditing(false);
      return;
    }
    if (habit.type === "numeric" && !Number.isFinite(Number(normalized))) {
      setValidationError("Enter a valid number");
      inputRef.current?.focus();
      return;
    }
    let payload: EntryPayload;
    if (habit.type === "numeric") {
      payload = { numeric_value: normalized, note: entry?.note };
    } else {
      const parsed = parseFlexibleTime(normalized);
      if (!parsed) {
        setValidationError("Enter a time like 7:30, 730, or 7:30am");
        inputRef.current?.focus();
        return;
      }
      payload = { time_value: parsed, note: entry?.note };
    }
    try {
      await onSave(payload);
      setEditing(false);
    } catch {
      // Persisted error state remains visible on the cell.
    }
  }

  async function commitDialog() {
    try {
      if (dialogMode === "note") {
        await onSave(typedPayload(noteDraft.trim() || null));
      } else if (habit.type === "boolean") {
        await onSave(
          doneDraft
            ? { boolean_state: "done", note: noteDraft.trim() || null }
            : noteDraft.trim()
              ? { note: noteDraft.trim() }
              : null,
        );
      } else if (habit.type === "select") {
        if (!selectDraft.length) await onSave(noteDraft.trim() ? { note: noteDraft.trim() } : null);
        else await onSave({ selected_option_ids: selectDraft, note: noteDraft.trim() || null });
      } else {
        const normalized = draft.trim();
        if (!normalized) await onSave(noteDraft.trim() ? { note: noteDraft.trim() } : null);
        else if (habit.type === "numeric") {
          if (!Number.isFinite(Number(normalized))) {
            setValidationError("Enter a valid number");
            return;
          }
          await onSave({ numeric_value: normalized, note: noteDraft.trim() || null });
        } else {
          const parsed = parseFlexibleTime(normalized);
          if (!parsed) {
            setValidationError("Enter a time like 7:30, 730, or 7:30am");
            return;
          }
          await onSave({ time_value: parsed, note: noteDraft.trim() || null });
        }
      }
      setDialogMode(null);
    } catch {
      // Keep the editor open so the user can retry without losing the draft.
    }
  }

  async function markSkipped(note = entry?.note) {
    try {
      await onSave({ boolean_state: "skip", note: note?.trim() || null });
      setEditing(false);
      setDialogMode(null);
    } catch {
      // Keep the active editor open so the user can retry.
    }
  }

  async function clearSkip() {
    try {
      await onSave(noteDraft.trim() ? { note: noteDraft.trim() } : null);
      setDialogMode(null);
    } catch {
      // Keep the dialog open so the user can retry.
    }
  }

  function toggleOption(optionId: string) {
    setSelectDraft((current) => {
      if (!habit.multi_select) return current.includes(optionId) ? [] : [optionId];
      return current.includes(optionId)
        ? current.filter((id) => id !== optionId)
        : [...current, optionId];
    });
  }

  function moveFocus(key: string) {
    const next = {
      ArrowLeft: [row, column - 1],
      ArrowRight: [row, column + 1],
      ArrowUp: [row - 1, column],
      ArrowDown: [row + 1, column],
    }[key];
    if (!next) return false;
    const target = document.querySelector<HTMLElement>(
      `[data-grid-cell][data-row="${next[0]}"][data-column="${next[1]}"]`,
    );
    target?.focus();
    return Boolean(target);
  }

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key.startsWith("Arrow") && moveFocus(event.key)) {
      event.preventDefault();
      return;
    }
    if (event.key.toLowerCase() === "n" && editable) {
      event.preventDefault();
      openDialog("note");
      return;
    }
    if (event.key.toLowerCase() === "s" && editable && scheduled && !isEditableTarget(event.target)) {
      event.preventDefault();
      void onSave({ boolean_state: "skip", note: entry?.note }).catch(() => undefined);
      return;
    }
    if ((event.key === " " && (habit.type === "boolean" || variant === "today")) || event.key === "Enter") {
      event.preventDefault();
      beginEditing();
    }
  }

  function handleDialogKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (
      event.key.toLowerCase() === "s" &&
      scheduled &&
      !event.ctrlKey &&
      !event.metaKey &&
      !event.altKey &&
      !isEditableTarget(event.target)
    ) {
      event.preventDefault();
      void markSkipped(noteDraft);
    }
  }

  function handleClick(event: MouseEvent<HTMLDivElement>) {
    // Don't reset an in-progress inline edit when the padding/label is clicked,
    // and let a double-click's dialog win instead of also firing the
    // single-click editor action.
    if (editing || (event.target as HTMLElement).tagName === "INPUT" || event.detail > 1) return;
    // Off-schedule cells never log on a single click; they require a deliberate
    // double-click (desktop) or long-press (touch) to open the editor.
    if (!scheduled) return;
    clearTimeout(clickTimerRef.current);
    clickTimerRef.current = setTimeout(() => beginEditing(), 200);
  }

  function handleDoubleClick(event: MouseEvent<HTMLDivElement>) {
    event.preventDefault();
    clearTimeout(clickTimerRef.current);
    // Scheduled cells double-click to the note dialog; off-schedule cells
    // double-click to the value editor (to log the off-schedule marker).
    if (!scheduled) {
      beginEditing();
      return;
    }
    openDialog("note");
  }

  function handlePointerDown(event: PointerEvent<HTMLDivElement>) {
    // Long-press opens the editor for off-schedule cells on touch, mirroring the
    // desktop double-click. Mouse uses double-click, so ignore it here.
    if (scheduled || event.pointerType === "mouse" || !editable || pending) return;
    clearTimeout(longPressRef.current);
    longPressRef.current = setTimeout(() => beginEditing(), 500);
  }

  function cancelLongPress() {
    clearTimeout(longPressRef.current);
  }

  const baseDescription =
    state === "value" ? value : state === "done" ? "done" : state === "skip" ? "skipped" : state;
  const stateDescription = offSchedule
    ? `${baseDescription}, off-schedule`
    : state === "excluded"
      ? "not scheduled, double-click or long-press to log"
      : baseDescription;
  const displayValue = variant === "today"
    ? state === "empty"
      ? habit.type === "boolean" ? "Mark done" : "Log value"
      : state === "done"
        ? "Done"
        : state === "skip"
          ? "Skipped"
          : state === "excluded"
            ? "Not scheduled"
            : value
    : state === "excluded" ? "＋" : state === "missed" ? "·" : state === "future" ? "" : value;
  const ariaLabel = `${habit.name}, ${date}, ${stateDescription}${entry?.note ? ", has note" : ""}${pending ? ", saving" : ""}${error ? `, save failed: ${error}` : ""}`;
  const color = conditionalColor(habit, entry);
  const style = {
    ...placement,
    "--habit-color": habit.color,
    ...(color ? { "--cell-band": color } : {}),
  } as CSSProperties;

  return (
    <>
      <div
        role={variant === "today" ? "button" : "gridcell"}
        tabIndex={editable ? 0 : -1}
        data-grid-cell
        data-date={date}
        data-habit={habit.name}
        data-row={row}
        data-column={column}
        data-state={state}
        data-goal={goal === null ? undefined : goal ? "met" : "missed"}
        className={`entry-cell ${variant === "today" ? "today-entry-cell " : ""}state-${state}${date === today ? " is-today" : ""}${offSchedule ? " is-off-schedule" : ""}${state === "excluded" ? " is-loggable" : ""}${pending ? " is-pending" : ""}${error ? " has-error" : ""}${entry?.note ? " has-note" : ""}${color ? " has-band" : ""}`}
        style={style}
        aria-label={ariaLabel}
        aria-disabled={!editable}
        title={`${ariaLabel}. Press N or double-click to edit note.`}
        onClick={handleClick}
        onDoubleClick={handleDoubleClick}
        onPointerDown={handlePointerDown}
        onPointerUp={cancelLongPress}
        onPointerCancel={cancelLongPress}
        onPointerLeave={cancelLongPress}
        onContextMenu={(event) => {
          event.preventDefault();
          openDialog("note");
        }}
        onKeyDown={handleKeyDown}
      >
        {editing && !compactViewport() ? (
          <div className="editor-field">
            <label htmlFor={`editor-${habit.id}-${date}`}>{habit.name} · {date}</label>
            <input
              ref={inputRef}
              id={`editor-${habit.id}-${date}`}
              value={draft}
              inputMode={habit.type === "numeric" ? "decimal" : "text"}
              aria-invalid={Boolean(validationError)}
              onChange={(event) => setDraft(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") void commitInline();
                if (event.key === "Escape") {
                  cancelledRef.current = true;
                  setEditing(false);
                }
                event.stopPropagation();
              }}
              onBlur={() => {
                if (cancelledRef.current) {
                  cancelledRef.current = false;
                  return;
                }
                void commitInline();
              }}
            />
          </div>
        ) : (
          <span className="cell-value">{displayValue}</span>
        )}
        {goal !== null && <span className="goal-marker" aria-hidden="true">{goal ? "↑" : "↓"}</span>}
        {entry?.note && <span className="note-marker" aria-hidden="true">◥</span>}
        {pending && <span className="pending-marker" aria-hidden="true">…</span>}
        {error && <span className="error-marker" aria-hidden="true">!</span>}
      </div>
      <Dialog.Root open={dialogMode !== null} onOpenChange={(open) => !open && setDialogMode(null)}>
        <Dialog.Portal>
          <Dialog.Overlay className="sheet-overlay" />
          <Dialog.Content
            className="editor-sheet"
            aria-describedby={undefined}
            onKeyDown={handleDialogKeyDown}
          >
            <Dialog.Title>{dialogMode === "note" ? "Entry note" : `Edit ${habit.name}`}</Dialog.Title>
            {dialogMode === "value" && habit.type === "select" ? (
              <div className="select-editor" role="group" aria-label={`${habit.name} options`}>
                {habit.select_options.map((option) => (
                  <button
                    key={option.id}
                    type="button"
                    className={selectDraft.includes(option.id) ? "select-choice selected" : "select-choice"}
                    aria-pressed={selectDraft.includes(option.id)}
                    onClick={() => toggleOption(option.id)}
                  >
                    <i style={{ background: option.color }} />{option.label}
                  </button>
                ))}
              </div>
            ) : dialogMode === "value" && habit.type === "time" ? (
              <div className="time-editor">
                <div className="form-field">
                  <label htmlFor={`sheet-${habit.id}-${date}`}>Time of day</label>
                  <input
                    id={`sheet-${habit.id}-${date}`}
                    type={timeEditorMode === "clock" ? "time" : "text"}
                    step={timeEditorMode === "clock" ? 60 : undefined}
                    value={draft}
                    placeholder={timeEditorMode === "text" ? "7:30am, 730, or 07:30" : undefined}
                    onChange={(event) => setDraft(event.target.value)}
                  />
                </div>
                <button
                  type="button"
                  className="time-editor-switch"
                  onClick={() => setTimeEditorMode((mode) => mode === "clock" ? "text" : "clock")}
                >
                  {timeEditorMode === "clock" ? "Type a flexible time" : "Use clock picker"}
                </button>
                {timeEditorMode === "text" && (
                  <p className="field-hint">Accepts 7, 730, 07:30, 7:30am, or 7 am.</p>
                )}
              </div>
            ) : dialogMode === "value" && habit.type === "boolean" ? (
              <div className="form-field">
                <span>Completion</span>
                <button
                  type="button"
                  className={doneDraft ? "select-choice selected" : "select-choice"}
                  aria-pressed={doneDraft}
                  onClick={() => setDoneDraft((current) => !current)}
                >
                  {doneDraft ? "Done ✓" : "Mark done"}
                </button>
              </div>
            ) : dialogMode === "value" ? (
              <div className="form-field">
                <label htmlFor={`sheet-${habit.id}-${date}`}>Value</label>
                <input
                  id={`sheet-${habit.id}-${date}`}
                  value={draft}
                  inputMode="decimal"
                  onChange={(event) => setDraft(event.target.value)}
                />
              </div>
            ) : null}
            <div className="form-field">
              <label htmlFor={`note-${habit.id}-${date}`}>Note</label>
              <textarea
                id={`note-${habit.id}-${date}`}
                value={noteDraft}
                maxLength={500}
                rows={4}
                placeholder="What made this day different?"
                onChange={(event) => setNoteDraft(event.target.value)}
              />
            </div>
            {validationError && <p className="form-error" role="alert">{validationError}</p>}
            <div className="sheet-actions">
              {scheduled && (
                <button
                  type="button"
                  className="secondary-button skip-button"
                  title={state === "skip" ? "Remove the skip from this day" : "Keyboard shortcut: S"}
                  onClick={() => void (state === "skip" ? clearSkip() : markSkipped(noteDraft))}
                >
                  {state === "skip" ? "Clear skip" : "Mark skipped"}
                </button>
              )}
              <Dialog.Close asChild><button type="button" className="secondary-button">Cancel</button></Dialog.Close>
              <button type="button" className="primary-button" onClick={() => void commitDialog()}>Save</button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </>
  );
}
