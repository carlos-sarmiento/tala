import { useEffect, useState } from "react";
import {
  DATE_RANGE_PRESETS,
  formatDateRange,
  presetDateRange,
  validateCustomRange,
  type DateRangePreset,
  type DateRangeSelection,
  type ResolvedDateRange,
} from "./dateRanges";

interface DateRangePickerProps {
  today: string;
  selection: DateRangeSelection;
  range: ResolvedDateRange;
  onPreset: (preset: Exclude<DateRangePreset, "custom">) => void;
  onCustom: (from: string, to: string) => void;
}

export function DateRangePicker({
  today,
  selection,
  range,
  onPreset,
  onCustom,
}: DateRangePickerProps) {
  const [customOpen, setCustomOpen] = useState(selection.preset === "custom");
  const [from, setFrom] = useState(selection.customFrom ?? presetDateRange(today, "1m").from);
  const [to, setTo] = useState(selection.customTo ?? today);
  const [error, setError] = useState<string>();

  useEffect(() => {
    if (selection.preset !== "custom") return;
    setFrom(selection.customFrom ?? presetDateRange(today, "1m").from);
    setTo(selection.customTo ?? today);
    setCustomOpen(true);
  }, [selection, today]);

  function applyCustom() {
    const validation = validateCustomRange(from, to, today);
    if (validation) {
      setError(validation);
      return;
    }
    setError(undefined);
    onCustom(from, to);
    setCustomOpen(false);
  }

  return (
    <div className="date-range-picker" aria-label="Date range">
      <div className="range-presets">
        {DATE_RANGE_PRESETS.map((preset) => (
          <button
            key={preset.value}
            type="button"
            aria-pressed={selection.preset === preset.value}
            className={selection.preset === preset.value ? "active" : undefined}
            onClick={() => {
              if (preset.value === "custom") {
                setCustomOpen((open) => !open);
                return;
              }
              setCustomOpen(false);
              setError(undefined);
              onPreset(preset.value);
            }}
          >
            {preset.label}
          </button>
        ))}
      </div>
      <span className="range-label">{formatDateRange(range)}</span>
      {customOpen && (
        <div className="custom-range-panel">
          <label><span>From</span><input type="date" value={from} max={today} onChange={(event) => setFrom(event.target.value)} /></label>
          <label><span>To</span><input type="date" value={to} max={today} onChange={(event) => setTo(event.target.value)} /></label>
          <button type="button" className="primary-button" onClick={applyCustom}>Apply</button>
          {error && <p role="alert">{error}</p>}
        </div>
      )}
    </div>
  );
}
