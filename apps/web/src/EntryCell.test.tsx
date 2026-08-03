import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { EntryCell } from "./EntryCell";
import type { Habit, Profile } from "./types";

const profile: Profile = {
  id: "p",
  timezone: "America/Chicago",
  week_start: "monday",
  time_format: "24h",
  theme: "light",
};

function habit(overrides: Partial<Habit> = {}): Habit {
  return {
    id: "h1",
    section_id: "s1",
    name: "Water",
    description: null,
    type: "numeric",
    color: "#0d9488",
    sort_order: 0,
    active_weekdays: [0, 1, 2, 3, 4, 5, 6],
    priority: false,
    show_streaks: true,
    streak_gradient: true,
    unit: "glasses",
    numeric_goal: null,
    time_goal: null,
    goal_operator: null,
    multi_select: false,
    conditional_styling_enabled: false,
    archived_at: null,
    select_options: [],
    conditional_bands: [],
    ...overrides,
  };
}

const today = "2026-08-03";

describe("EntryCell", () => {
  it("discards the inline draft on Escape instead of committing it", async () => {
    const onSave = vi.fn().mockResolvedValue(undefined);
    render(<EntryCell habit={habit()} date={today} today={today} profile={profile} row={0} column={0} pending={false} onSave={onSave} />);
    fireEvent.click(screen.getByRole("gridcell"));
    const input = await screen.findByRole("textbox");
    fireEvent.change(input, { target: { value: "5" } });
    fireEvent.keyDown(input, { key: "Escape" });
    fireEvent.blur(input);
    expect(onSave).not.toHaveBeenCalled();
  });

  it("saves a note-only entry when a select cell has a note but no selection", async () => {
    const onSave = vi.fn().mockResolvedValue(undefined);
    const select = habit({
      type: "select",
      unit: null,
      select_options: [{ id: "o1", label: "Good", color: "#16a34a", sort_order: 0 }],
    });
    render(<EntryCell habit={select} date={today} today={today} profile={profile} row={0} column={0} pending={false} onSave={onSave} />);
    fireEvent.click(screen.getByRole("gridcell"));
    const note = await screen.findByLabelText("Note");
    fireEvent.change(note, { target: { value: "just a note" } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(onSave).toHaveBeenCalledWith({ note: "just a note" });
  });
});
