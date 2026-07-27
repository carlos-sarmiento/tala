import * as Dialog from "@radix-ui/react-dialog";
import { useEffect, useRef, useState, type CSSProperties, type KeyboardEvent, type MouseEvent } from "react";
import { cellState, conditionalColor, formatCellValue, goalSatisfied } from "./gridModel";
import type { Entry, EntryPayload, Habit, Profile } from "./types";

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
  onSave: (payload: EntryPayload | null) => Promise<void>;
}

function compactViewport(): boolean {
  return typeof window !== "undefined" && window.matchMedia("(max-width: 768px)").matches;
}

export function EntryCell(props: EntryCellProps) {
  const { habit, entry, date, today, profile, row, column, pending, error, onSave } = props;
  const state = cellState(habit, entry, date, today);
  const goal = goalSatisfied(habit, entry);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");
  const [validationError, setValidationError] = useState<string>();
  const inputRef = useRef<HTMLInputElement>(null);
  const editable = state !== "excluded" && state !== "future" && habit.type !== "select";
  const value = formatCellValue(habit, entry, profile);

  useEffect(() => {
    if (editing && !compactViewport()) inputRef.current?.focus();
  }, [editing]);

  function beginEditing() {
    if (!editable || pending) return;
    if (habit.type === "boolean") {
      const next = state === "done" ? { boolean_state: "skip" as const } : state === "skip" ? null : { boolean_state: "done" as const };
      void onSave(next).catch(() => undefined);
      return;
    }
    setDraft(entry?.numeric_value ?? entry?.time_value ?? "");
    setValidationError(undefined);
    setEditing(true);
  }

  async function commit() {
    const normalized = draft.trim();
    if (!normalized) {
      try {
        await onSave(null);
        setEditing(false);
      } catch {
        // The cell retains its editor while the persisted error is shown in-grid.
      }
      return;
    }
    if (habit.type === "numeric") {
      if (!Number.isFinite(Number(normalized))) {
        setValidationError("Enter a valid number");
        inputRef.current?.focus();
        return;
      }
      try {
        await onSave({ numeric_value: normalized, note: entry?.note });
        setEditing(false);
      } catch {
        return;
      }
    } else {
      try {
        await onSave({ time_value: normalized, note: entry?.note });
        setEditing(false);
      } catch {
        return;
      }
    }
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
    if (event.key.toLowerCase() === "s" && editable) {
      event.preventDefault();
      void onSave({ boolean_state: "skip", note: entry?.note }).catch(() => undefined);
      return;
    }
    if ((event.key === " " && habit.type === "boolean") || event.key === "Enter") {
      event.preventDefault();
      beginEditing();
    }
  }

  function handleClick(event: MouseEvent<HTMLDivElement>) {
    if ((event.target as HTMLElement).tagName !== "INPUT") beginEditing();
  }

  const stateDescription =
    state === "value" ? value : state === "done" ? "done" : state === "skip" ? "skipped" : state;
  const ariaLabel = `${habit.name}, ${date}, ${stateDescription}${entry?.note ? ", has note" : ""}${pending ? ", saving" : ""}${error ? `, save failed: ${error}` : ""}`;
  const color = conditionalColor(habit, entry);
  const style = {
    "--habit-color": habit.color,
    ...(color ? { "--cell-band": color } : {}),
  } as CSSProperties;

  const editor = (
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
          if (event.key === "Enter") void commit();
          if (event.key === "Escape") setEditing(false);
          event.stopPropagation();
        }}
        onBlur={() => {
          if (!compactViewport()) void commit();
        }}
      />
      {validationError && <span role="alert">{validationError}</span>}
    </div>
  );

  return (
    <>
      <div
        role="gridcell"
        tabIndex={editable ? 0 : -1}
        data-grid-cell
        data-date={date}
        data-habit={habit.name}
        data-row={row}
        data-column={column}
        data-state={state}
        data-goal={goal === null ? undefined : goal ? "met" : "missed"}
        className={`entry-cell state-${state}${date === today ? " is-today" : ""}${pending ? " is-pending" : ""}${error ? " has-error" : ""}${entry?.note ? " has-note" : ""}${color ? " has-band" : ""}`}
        style={style}
        aria-label={ariaLabel}
        aria-disabled={!editable}
        title={ariaLabel}
        onClick={handleClick}
        onKeyDown={handleKeyDown}
      >
        {editing && !compactViewport() ? editor : (
          <span className="cell-value">
            {state === "excluded" ? "⊘" : state === "missed" ? "·" : state === "future" ? "" : value}
          </span>
        )}
        {goal !== null && <span className="goal-marker" aria-hidden="true">{goal ? "↑" : "↓"}</span>}
        {entry?.note && <span className="note-marker" aria-hidden="true">◥</span>}
        {pending && <span className="pending-marker" aria-hidden="true">…</span>}
        {error && <span className="error-marker" aria-hidden="true">!</span>}
      </div>
      <Dialog.Root open={editing && compactViewport()} onOpenChange={setEditing}>
        <Dialog.Portal>
          <Dialog.Overlay className="sheet-overlay" />
          <Dialog.Content className="editor-sheet" aria-describedby={undefined}>
            <Dialog.Title>Edit entry</Dialog.Title>
            {editor}
            <div className="sheet-actions">
              <Dialog.Close asChild><button type="button" className="secondary-button">Cancel</button></Dialog.Close>
              <button type="button" className="primary-button" onClick={() => void commit()}>Save</button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </>
  );
}
