import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DateRangePicker } from "./DateRangePicker";
import type { DateRangeSelection } from "./dateRanges";

const today = "2026-08-03";

function setup(onCustom = vi.fn()) {
  const selection: DateRangeSelection = { preset: "custom", customFrom: "2026-07-01", customTo: "2026-08-01" };
  render(
    <DateRangePicker
      today={today}
      selection={selection}
      range={{ from: "2026-07-01", to: "2026-08-01" }}
      onPreset={vi.fn()}
      onCustom={onCustom}
    />,
  );
  return { onCustom };
}

describe("DateRangePicker custom validation", () => {
  it("rejects a range longer than the cap and does not apply it", () => {
    const { onCustom } = setup();
    fireEvent.change(screen.getByLabelText("From"), { target: { value: "2025-01-01" } });
    fireEvent.change(screen.getByLabelText("To"), { target: { value: today } });
    fireEvent.click(screen.getByRole("button", { name: "Apply" }));
    expect(screen.getByRole("alert")).toHaveTextContent(/366 days or fewer/);
    expect(onCustom).not.toHaveBeenCalled();
  });

  it("applies a valid in-bounds range", () => {
    const { onCustom } = setup();
    fireEvent.change(screen.getByLabelText("From"), { target: { value: "2026-07-10" } });
    fireEvent.change(screen.getByLabelText("To"), { target: { value: "2026-07-20" } });
    fireEvent.click(screen.getByRole("button", { name: "Apply" }));
    expect(onCustom).toHaveBeenCalledWith("2026-07-10", "2026-07-20");
  });
});
