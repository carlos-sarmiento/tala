import * as Dialog from "@radix-ui/react-dialog";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState, type FormEvent } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "./api";
import { addDays } from "./dates";
import type { ChartConfig, ChartInput, ChartType, Habit, HabitStats, Stats } from "./types";

function minutes(value: string | null): number | null {
  if (!value) return null;
  const [hour, minute] = value.split(":").map(Number);
  return hour * 60 + minute;
}

function chartRange(chart: ChartConfig, today: string): [string, string] {
  if (chart.range_kind === "ytd") return [`${today.slice(0, 4)}-01-01`, today];
  if (chart.range_kind === "custom") {
    return [
      typeof chart.config.from === "string" ? chart.config.from : addDays(today, -29),
      typeof chart.config.to === "string" ? chart.config.to : today,
    ];
  }
  const days = Number.parseInt(chart.range_kind, 10);
  return [addDays(today, -(days - 1)), today];
}

function habitInRange(habit: HabitStats, chart: ChartConfig, today: string): HabitStats {
  const [from, to] = chartRange(chart, today);
  const points = habit.points.filter((point) => point.date >= from && point.date <= to);
  const tracked = points.filter((point) => point.tracked).length;
  const possible = points.filter((point) => !point.excluded && !point.skipped).length;
  const goalPoints = points.filter((point) => point.goal_met !== null);
  const goalDays = goalPoints.filter((point) => point.goal_met).length;
  const numeric = points
    .map((point) => point.numeric_value)
    .filter((value): value is string => value !== null)
    .map(Number);
  return {
    ...habit,
    points,
    tracked_days: tracked,
    possible_days: possible,
    tracking_rate: possible ? Math.round((tracked * 100) / possible) : 0,
    goal_days: habit.goal_days === null ? null : goalDays,
    goal_possible_days: habit.goal_days === null ? null : goalPoints.length,
    goal_rate:
      habit.goal_days === null || !goalPoints.length
        ? null
        : Math.round((goalDays * 100) / goalPoints.length),
    average: numeric.length
      ? String(numeric.reduce((total, value) => total + value, 0) / numeric.length)
      : null,
    latest_value: points.some((point) => point.tracked) ? habit.latest_value : null,
  };
}

function StatCard({ label, value, note }: { label: string; value: string | number; note: string }) {
  return <article className="stat-card"><p>{label}</p><strong>{value}</strong><span>{note}</span></article>;
}

function SummaryChart({ habit }: { habit?: HabitStats }) {
  if (!habit) return <p className="chart-empty">Choose a habit for this card.</p>;
  return <div className="summary-chart"><strong>{habit.latest_value ?? "No value"}</strong><span>{habit.average ? `Average ${Number(habit.average).toFixed(1)} ${habit.unit ?? ""}` : `${habit.tracking_rate}% tracked`}</span><small>{habit.tracked_days} tracked · {habit.possible_days - habit.tracked_days} missing</small></div>;
}

function HeatmapChart({ habit }: { habit?: HabitStats }) {
  if (!habit) return <p className="chart-empty">Choose a habit for this heatmap.</p>;
  return <div className="heatmap-wrap"><div className="heatmap" aria-label={`${habit.name} heatmap`}>{habit.points.map((point) => <span key={point.date} title={`${point.date}: ${point.skipped ? "skipped" : point.tracked ? "tracked" : "missed"}`} className={point.excluded ? "excluded" : point.skipped ? "skipped" : point.tracked ? "tracked" : "missed"} />)}</div><small>{habit.tracked_days} tracked · {habit.possible_days - habit.tracked_days} missing</small></div>;
}

function TrendChart({ habits, colors }: { habits: HabitStats[]; colors: Map<string, string> }) {
  if (!habits.length) return <p className="chart-empty">Choose numeric or time habits.</p>;
  const dates = habits[0].points.map((point) => point.date);
  const data = dates.map((date, index) => ({
    date: date.slice(5),
    ...Object.fromEntries(habits.map((habit) => [habit.habit_id, habit.points[index]?.numeric_value !== null ? Number(habit.points[index]?.numeric_value) : minutes(habit.points[index]?.time_value ?? null)])),
  }));
  return <div className="line-chart"><ResponsiveContainer width="100%" height={240}><LineChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: -12 }}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="date" minTickGap={28} /><YAxis /><Tooltip /><Legend />{habits.map((habit) => <Line key={habit.habit_id} type="monotone" dataKey={habit.habit_id} name={habit.name} stroke={colors.get(habit.habit_id) ?? "#2563eb"} dot={false} connectNulls />)}</LineChart></ResponsiveContainer><small>{habits.map((habit) => `${habit.name}: ${habit.tracked_days} tracked`).join(" · ")}</small></div>;
}

function SpanChart({ habits }: { habits: HabitStats[] }) {
  if (habits.length < 2) return <p className="chart-empty">Choose a start and end time habit.</p>;
  const [start, end] = habits;
  const points = start.points.slice(-30);
  const endByDate = new Map(end.points.map((point) => [point.date, point]));
  return <div className="span-chart">{points.map((point) => {
    const endPoint = endByDate.get(point.date);
    const startValue = minutes(point.time_value);
    const endValue = minutes(endPoint?.time_value ?? null);
    if (startValue === null || endValue === null) return <div className="span-row" key={point.date}><span>{point.date.slice(5)}</span><i className="missing-span" title={`${point.date}: missing`} /></div>;
    const normalizedEnd = endValue <= startValue ? endValue + 1440 : endValue;
    const left = Math.max(0, ((startValue - 1080) / 840) * 100);
    const width = Math.min(100 - left, ((normalizedEnd - startValue) / 840) * 100);
    return <div className="span-row" key={point.date}><span>{point.date.slice(5)}</span><i style={{ marginLeft: `${left}%`, width: `${Math.max(width, 2)}%` }} title={`${point.date}: ${point.time_value} → ${endPoint?.time_value}`} /></div>;
  })}<small>{points.filter((point) => point.time_value).length} start samples shown</small></div>;
}

type ChartCardProps = { chart: ChartConfig; stats: Stats; habits: Habit[]; today: string; index: number; total: number; onEdit: () => void; onDelete: () => void; onMove: (direction: -1 | 1) => void };

function ChartCard({ chart, stats, habits, today, index, total, onEdit, onDelete, onMove }: ChartCardProps) {
  const ids = chart.config.habit_ids ?? [];
  const selected = ids.map((id) => stats.habits.find((habit) => habit.habit_id === id)).filter((habit): habit is HabitStats => Boolean(habit)).map((habit) => habitInRange(habit, chart, today));
  const colors = new Map(habits.map((habit) => [habit.id, habit.color]));
  return <article className="chart-card"><header><div><h3>{chart.name}</h3><span>{chart.range_kind.toUpperCase()} · {selected.map((habit) => habit.name).join(" + ")}</span></div><div className="chart-actions"><button type="button" className="icon-button" aria-label={`Move ${chart.name} up`} disabled={index === 0} onClick={() => onMove(-1)}>↑</button><button type="button" className="icon-button" aria-label={`Move ${chart.name} down`} disabled={index === total - 1} onClick={() => onMove(1)}>↓</button><button type="button" className="icon-button" aria-label={`Edit ${chart.name}`} onClick={onEdit}>✎</button><button type="button" className="icon-button" aria-label={`Delete ${chart.name}`} onClick={onDelete}>×</button></div></header><div className="chart-body">{chart.type === "summary" ? <SummaryChart habit={selected[0]} /> : chart.type === "heatmap" ? <HeatmapChart habit={selected[0]} /> : chart.type === "line" ? <TrendChart habits={selected} colors={colors} /> : <SpanChart habits={selected} />}</div></article>;
}

const blankChart = (): ChartInput => ({ name: "", type: "line", range_kind: "30d", config: { habit_ids: [] } });

export function DashboardPage() {
  const queryClient = useQueryClient();
  const contextQuery = useQuery({ queryKey: ["context"], queryFn: api.context });
  const habitsQuery = useQuery({ queryKey: ["habits"], queryFn: () => api.habits() });
  const chartsQuery = useQuery({ queryKey: ["charts"], queryFn: api.charts });
  const today = contextQuery.data?.today;
  const from = today ? addDays(today, -364) : undefined;
  const statsQuery = useQuery({ queryKey: ["stats", from, today], queryFn: () => api.stats(from!, today!), enabled: Boolean(from && today) });
  const [builderOpen, setBuilderOpen] = useState(false);
  const [editingId, setEditingId] = useState<string>();
  const [draft, setDraft] = useState<ChartInput>(blankChart);
  const [error, setError] = useState<string>();

  const loading = contextQuery.isPending || habitsQuery.isPending || chartsQuery.isPending || statsQuery.isPending;
  const habits = useMemo(() => habitsQuery.data ?? [], [habitsQuery.data]);
  const charts = chartsQuery.data ?? [];
  const stats = statsQuery.data;
  const eligible = useMemo(() => habits.filter((habit) => draft.type === "line" ? ["numeric", "time"].includes(habit.type) : draft.type === "span" ? habit.type === "time" : true), [habits, draft.type]);

  function openBuilder(chart?: ChartConfig) {
    setEditingId(chart?.id);
    setDraft(chart ? { name: chart.name, type: chart.type, range_kind: chart.range_kind, config: chart.config, sort_order: chart.sort_order } : blankChart());
    setError(undefined);
    setBuilderOpen(true);
  }

  async function saveChart(event: FormEvent) {
    event.preventDefault();
    const ids = (draft.config.habit_ids as string[]) ?? [];
    if (!ids.length || (draft.type === "span" && ids.length !== 2)) {
      setError(draft.type === "span" ? "Span charts require exactly two time habits." : "Choose at least one habit.");
      return;
    }
    try {
      if (editingId) await api.updateChart(editingId, draft);
      else await api.createChart({ ...draft, sort_order: charts.length });
      await queryClient.invalidateQueries({ queryKey: ["charts"] });
      setBuilderOpen(false);
      setEditingId(undefined);
      setDraft(blankChart());
      setError(undefined);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to save chart");
    }
  }

  async function moveChart(index: number, direction: -1 | 1) {
    const chart = charts[index];
    const target = charts[index + direction];
    if (!chart || !target) return;
    await Promise.all([api.updateChart(chart.id, { sort_order: target.sort_order }), api.updateChart(target.id, { sort_order: chart.sort_order })]);
    await queryClient.invalidateQueries({ queryKey: ["charts"] });
  }

  if (loading) return <div className="loading-panel" role="status">Building insights…</div>;
  if (!stats || !today) return <div className="error-panel" role="alert">Unable to load Dashboard.</div>;
  return <section className="dashboard-page"><div className="page-heading"><div><p className="eyebrow">Last 365 days</p><h1>Dashboard</h1></div><button type="button" className="primary-button" onClick={() => openBuilder()}>New chart</button></div><div className="stats-grid"><StatCard label="Tracking rate" value={`${stats.tracking_rate}%`} note={`${stats.total_tracked} of ${stats.total_possible} active days`} /><StatCard label="Goal rate" value={`${stats.goal_rate}%`} note={`${stats.total_goal_met} targets met`} /><StatCard label="Perfect days" value={stats.perfect_days} note="Priority habits only" /><StatCard label="Best streak" value={stats.best_tracking_streak} note={stats.best_tracking_streak_habit ?? "No streak yet"} /></div><section className="habit-stats"><h2>Habits</h2><div className="habit-stat-list">{stats.habits.map((habit) => <article key={habit.habit_id}><span><strong>{habit.name}</strong><small>{habit.latest_value ?? "No recent value"}</small></span><span><strong>{habit.tracking_current_streak}</strong><small>tracking streak</small></span><span><strong>{habit.goal_current_streak ?? "—"}</strong><small>goal streak</small></span><span><strong>{habit.tracking_rate}%</strong><small>tracked</small></span></article>)}</div></section><section className="charts-section"><h2>Saved charts</h2><div className="charts-grid">{charts.map((chart, index) => <ChartCard key={chart.id} chart={chart} stats={stats} habits={habits} today={today} index={index} total={charts.length} onEdit={() => openBuilder(chart)} onMove={(direction) => void moveChart(index, direction)} onDelete={async () => { await api.deleteChart(chart.id); await queryClient.invalidateQueries({ queryKey: ["charts"] }); }} />)}</div></section><Dialog.Root open={builderOpen} onOpenChange={setBuilderOpen}><Dialog.Portal><Dialog.Overlay className="modal-overlay" /><Dialog.Content className="chart-builder" aria-describedby={undefined}><header className="modal-header"><Dialog.Title>{editingId ? "Edit chart" : "New chart"}</Dialog.Title><Dialog.Close className="icon-button" aria-label="Close chart editor">×</Dialog.Close></header><form onSubmit={saveChart}><div className="form-grid"><label className="form-field"><span>Name</span><input required value={draft.name} onChange={(event) => setDraft({ ...draft, name: event.target.value })} /></label><label className="form-field"><span>Type</span><select value={draft.type} onChange={(event) => setDraft({ ...draft, type: event.target.value as ChartType, config: { habit_ids: [] } })}><option value="summary">Summary</option><option value="heatmap">Heatmap</option><option value="line">Line</option><option value="span">Span</option></select></label><label className="form-field"><span>Range</span><select value={draft.range_kind} onChange={(event) => setDraft({ ...draft, range_kind: event.target.value as ChartInput["range_kind"] })}><option value="7d">7 days</option><option value="30d">30 days</option><option value="90d">90 days</option><option value="365d">365 days</option><option value="ytd">Year to date</option></select></label></div><fieldset className="habit-picker"><legend>Habits</legend>{eligible.map((habit) => { const ids = (draft.config.habit_ids as string[]) ?? []; return <label key={habit.id}><input type="checkbox" checked={ids.includes(habit.id)} onChange={() => setDraft({ ...draft, config: { habit_ids: ids.includes(habit.id) ? ids.filter((id) => id !== habit.id) : [...ids, habit.id] } })} /><i style={{ background: habit.color }} />{habit.name}</label>; })}</fieldset>{error && <p className="form-error" role="alert">{error}</p>}<div className="modal-actions"><Dialog.Close asChild><button type="button" className="secondary-button">Cancel</button></Dialog.Close><button type="submit" className="primary-button">{editingId ? "Save changes" : "Create chart"}</button></div></form></Dialog.Content></Dialog.Portal></Dialog.Root></section>;
}
