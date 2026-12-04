"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Activity, Award, ChevronRight, ClipboardList, RefreshCw, ShieldAlert, TrendingUp, UsersRound, Plus, Upload, Coins } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { EmployeeForm } from "@/components/employee-form";
import "./dashboard-parity.css";
import { RequireAuth, useAuth } from "@/components/auth-provider";
import { useLanguage } from "@/components/language-provider";
import { apiRequest } from "@/lib/api";
import { DashboardAnalytics } from "./dashboard-analytics";

type Comparison = { current: number; previous: number; delta: string };
type PriorityData = { promotion_pipeline?: { eligible_now: number; due_three: number; due_six: number }; increment_queue?: { due_now: number; next_30: number; next_60: number; next_90: number }; attention_signals?: { active_sanctions: number; sanction_delay_months: number; other_track: number } };
type Dashboard = PriorityData & { comparative_ytd?: { employees: Comparison; commendations: Comparison; sanctions: Comparison }; total_employees: number; active_employees: number; active_sanctions: number; commendations_this_year: number; eligible_promotions: number; increments_due: number; departments: { name: string; count: number }[]; upcoming: { name: string; current_title: string; months_remaining: number }[]; recent_activity: { action: string; description: string; actor: string | null; date: string }[] };

export default function DashboardPage() { return <RequireAuth><DashboardWorkspace /></RequireAuth>; }
function DashboardWorkspace() {
  const { t } = useLanguage();
  const { user } = useAuth();
  const identity = user?.id ?? "local";
  const [roleState, setRoleState] = useState<{ identity: string; role: string } | null>(null);
  const [creating, setCreating] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    void apiRequest<{ role: string }>("/api/session", { signal: controller.signal, cache: "no-store" })
      .then(value => { if (!controller.signal.aborted) setRoleState({ identity, role: value.role }); })
      .catch(() => { if (!controller.signal.aborted) setRoleState(null); });
    return () => controller.abort();
  }, [identity]);
  const isAdmin = roleState?.identity === identity && roleState.role === "admin";
  const [data, setData] = useState<Dashboard | null>(null); const [error, setError] = useState(""); const [loading, setLoading] = useState(true); const sequence = useRef(0);
  const load = useCallback(async () => { const id = ++sequence.current; setLoading(true); setError(""); try { const result = await apiRequest<Dashboard>("/api/dashboard"); if (id === sequence.current) setData(result); } catch (reason) { if (id === sequence.current) setError(reason instanceof Error ? reason.message : "Dashboard could not be loaded."); } finally { if (id === sequence.current) setLoading(false); } }, []);
  useEffect(() => { const timer = window.setTimeout(() => void load(), 0); const requests = sequence; return () => { window.clearTimeout(timer); requests.current++; }; }, [load]);
  return <AppShell activePath="/dashboard"><div className="dashboard-workspace"><header className="page-header"><div><p className="breadcrumb">{t("Overview")} <ChevronRight size={13} /> {t("Dashboard")}</p><h1>{t("Dashboard")}</h1><p>{t("A current view of your workforce and the decisions awaiting review.")}</p></div><div className="header-actions">{isAdmin && <Link className="button button-secondary" href="/reports"><ClipboardList size={16} aria-hidden="true" />{t("Yearly reports")}</Link>}<button className="button button-secondary" disabled={loading} onClick={() => void load()}><RefreshCw size={16} />{t("Refresh")}</button></div></header>
    {error && <p role="alert">{t(error)} <button className="button button-secondary" onClick={() => void load()}>{t("Retry")}</button></p>}{loading && !data && <p role="status">{t("Loading dashboard...")}</p>}
    <div className="dashboard-shortcuts"><button className="button button-primary" onClick={() => setCreating(true)}><Plus size={17} />{t("Add employee")}</button>{isAdmin && <Link className="button button-secondary" href="/imports"><Upload size={17} />{t("Import data")}</Link>}</div>
    {data && <>{data.increments_due > 0 && <section className="dashboard-increments" aria-label={t("Salary increments")}><Coins size={21} aria-hidden="true" /><strong>{t("{count} annual increments due", { count: data.increments_due })}</strong><Link className="button button-secondary" href="/promotions">{t("Review progression")}</Link></section>}<section className="dashboard-metrics" aria-label={t("Workforce overview")}><Metric icon={<UsersRound size={19} />} value={data.total_employees} label="Employees" detail={data.comparative_ytd ? t("{delta} new YTD", { delta: data.comparative_ytd.employees.delta }) : t("{count} active", { count: data.active_employees })} /><Metric icon={<TrendingUp size={19} />} value={data.eligible_promotions} label="Eligible for promotion" detail={t("+{count} eligible now", { count: data.eligible_promotions })} /><Metric icon={<Award size={19} />} value={data.commendations_this_year} label="Commendations" detail={data.comparative_ytd ? t("{delta} vs previous YTD", { delta: data.comparative_ytd.commendations.delta }) : "Issued this calendar year"} /><Metric icon={<ShieldAlert size={19} />} value={data.active_sanctions} label="Active sanctions" detail={data.comparative_ytd ? t("{delta} issued vs previous YTD", { delta: data.comparative_ytd.sanctions.delta }) : "Open disciplinary actions"} /></section>
    <DashboardAnalytics />
    <div className="dashboard-grid dashboard-insights"><TimelinePanel /><PrioritySignals data={data} /></div>
    <div className="dashboard-grid"><section className="dashboard-panel"><div className="dashboard-panel-heading"><div><h2>{t("Workforce by unit")}</h2><p>{t("Active employees")}</p></div><Link href="/org-hierarchy">{t("View hierarchy")}</Link></div>{data.departments.length ? <div className="dashboard-bars dashboard-workforce-list" role="region" aria-label={t("Workforce by unit")} tabIndex={0}>{data.departments.map((row) => <div key={row.name}><div><span>{row.name}</span><b>{row.count}</b></div><i><span style={{ width: `${Math.max(3, row.count / Math.max(...data.departments.map((entry) => entry.count)) * 100)}%` }} /></i></div>)}</div> : <p>{t("No active employees to display.")}</p>}</section>
    <section className="dashboard-panel"><div className="dashboard-panel-heading"><div><h2>{t("Progression queue")}</h2><p>{t("Within the next 12 months")}</p></div><Link href="/promotions">{t("Review progression")}</Link></div>{data.upcoming.length ? data.upcoming.map((row, index) => <div className="dashboard-row" key={`${row.name}-${index}`}><span><b>{row.name}</b><small>{row.current_title}</small></span><b>{row.months_remaining === 0 ? t("Eligible") : t("{count} mo", { count: row.months_remaining })}</b></div>) : <p>{t("No upcoming progression records.")}</p>}</section>
    <section className="dashboard-panel dashboard-activity"><div className="dashboard-panel-heading"><div><h2>{t("Recent activity")}</h2><p>{t("Latest five recorded actions")}</p></div><Activity size={18} /></div>{data.recent_activity.length ? data.recent_activity.map((row, index) => <div className="dashboard-row" key={`${row.date}-${index}`}><span><b>{row.description || row.action}</b><small>{row.actor || t("System")} · {row.date.slice(0, 10)}</small></span></div>) : <p>{t("No activity recorded yet.")}</p>}</section></div></>}
    {creating && <EmployeeForm employee={null} onClose={() => setCreating(false)} onSaved={() => { setCreating(false); void load(); }} />}
  </div></AppShell>;
}
function Metric({ icon, value, label, detail }: { icon: React.ReactNode; value: number; label: string; detail: string }) { const { t } = useLanguage(); return <div className="dashboard-metric"><span>{icon}</span><div><small>{t(label)}</small><b>{value}</b><small>{t(detail)}</small></div></div>; }

function PrioritySignals({ data }: { data: PriorityData }) {
  const { t } = useLanguage();
  if (!data.promotion_pipeline || !data.increment_queue || !data.attention_signals) return null;
  const pipeline = data.promotion_pipeline;
  const queue = data.increment_queue;
  const max = Math.max(1, ...Object.values(queue));
  return <section className="dashboard-panel dashboard-priority" aria-labelledby="priority-signals-title">
    <h2 id="priority-signals-title">{t("Priority signals")}</h2>
    <section className="priority-block" aria-label={t("Promotion pipeline")}><h3>{t("Promotion pipeline")}</h3><div className="priority-metrics">{[["Eligible now", pipeline.eligible_now], ["Due in 1\u20133 months", pipeline.due_three], ["Due in 4\u20136 months", pipeline.due_six]].map(([label, count]) => <div key={label}><b>{count}</b><small>{t(String(label))}</small></div>)}</div></section>
    <section className="priority-block" aria-label={t("Salary increment queue")}><h3>{t("Salary increment queue")}</h3><div className="dashboard-bars">{[["Due now", queue.due_now], ["Next 30 days", queue.next_30], ["31\u201360 days", queue.next_60], ["61\u201390 days", queue.next_90]].map(([label, count]) => <div key={label}><div><span>{t(String(label))}</span><b>{count}</b></div><i><span style={{ width: `${Number(count) / max * 100}%` }} /></i></div>)}</div></section>
    <Link className="dashboard-row" href="/sanctions"><span><b>{t("Active sanctions")}</b><small>{t("Open disciplinary actions")}</small></span><b>{data.attention_signals.active_sanctions}</b></Link>
    <Link className="dashboard-row" href="/sanctions"><span><b>{t("Sanction delay months")}</b><small>{t("Total months added to promotion races")}</small></span><b>{data.attention_signals.sanction_delay_months}</b></Link>
    <Link className="dashboard-row" href="/"><span><b>{t("Other track")}</b><small>{t("Employees outside the configured promotion tracks")}</small></span><b>{data.attention_signals.other_track}</b></Link>
  </section>;
}

type Period = "week" | "month" | "year" | "ytd";
type SingleMeasure = "headcount" | "promotions" | "increments";
type Measure = SingleMeasure | "all";
type Bucket = { start: string; end_exclusive: string; headcount: number; promotions: number; increments: number };
const measureNames: Record<Measure, string> = { all: "Workforce overview", headcount: "Headcount", promotions: "Promotions", increments: "Salary increments" };

function TimelinePanel() {
  const { t } = useLanguage();
  const [period, setPeriod] = useState<Period>("ytd");
  const [measure, setMeasure] = useState<Measure>("all");
  const [buckets, setBuckets] = useState<Bucket[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const sequence = useRef(0);
  const load = useCallback(async () => {
    const id = ++sequence.current;
    setLoading(true); setError("");
    try {
      const result = await apiRequest<{ buckets: Bucket[] }>(`/api/dashboard/timeline?period=${period}`);
      if (id === sequence.current) setBuckets(result.buckets);
    } catch (reason) {
      if (id === sequence.current) setError(reason instanceof Error ? reason.message : "Timeline could not be loaded.");
    } finally { if (id === sequence.current) setLoading(false); }
  }, [period]);
  useEffect(() => {
    const timer = window.setTimeout(() => void load(), 0);
    const requests = sequence;
    return () => { window.clearTimeout(timer); requests.current++; };
  }, [load]);
  const measures: SingleMeasure[] = measure === "all" ? ["headcount", "promotions", "increments"] : [measure];
  const max = measure === "all" ? 100 : Math.max(1, ...(buckets ?? []).map((row) => row[measure]));
  const series = measures.map(key => {
    const seriesMax = measure === "all" ? Math.max(1, ...(buckets ?? []).map(row => row[key])) : max;
    return { key, points: (buckets ?? []).map((row, index, rows) => `${rows.length === 1 ? 320 : 24 + index * 592 / (rows.length - 1)},${176 - row[key] / seriesMax * 144}`).join(" ") };
  });
  return <section className="dashboard-panel dashboard-timeline" aria-labelledby="timeline-title">
    <div className="dashboard-panel-heading"><div><h2 id="timeline-title">{t("Workforce timeline")}</h2><p>{t("Track staffing and progression over time")}</p></div>
      <div className="timeline-controls"><label>{t("Period")}<select value={period} onChange={(event) => { sequence.current++; setBuckets(null); setLoading(true); setPeriod(event.target.value as Period); }}><option value="week">{t("Last 7 days")}</option><option value="month">{t("Last 28 days")}</option><option value="year">{t("Last 12 months")}</option><option value="ytd">{t("Year to date")}</option></select></label>
        <label>{t("Measure")}<select value={measure} onChange={(event) => setMeasure(event.target.value as Measure)}><option value="headcount">{t("Headcount")}</option><option value="promotions">{t("Promotions")}</option><option value="increments">{t("Salary increments")}</option><option value="all">{t("All")}</option></select></label></div></div>
    {loading && <p role="status">{t("Loading timeline...")}</p>}
    {error && <p role="alert">{t(error)} <button className="button button-secondary" onClick={() => void load()}>{t("Retry")}</button></p>}
    {!loading && !error && buckets && <><svg className="timeline-chart" viewBox="0 0 640 200" preserveAspectRatio="none" role="img" aria-label={t("{measure} over the selected period; exact values are in the table below", { measure: t(measureNames[measure]) })}><line x1="24" y1="176" x2="616" y2="176" /><line x1="24" y1="104" x2="616" y2="104" /><line x1="24" y1="32" x2="616" y2="32" /><g>{series.map(row => <polyline key={row.key} className={`timeline-series-${row.key}`} points={row.points} />)}</g></svg>
      {measure === "all" && <><div className="timeline-legend">{measures.map(key => <span className={`timeline-series-${key}`} key={key}>{t(measureNames[key])}</span>)}</div><p className="timeline-note">{t("Each series is indexed to its own peak (100%); exact counts remain in the table.")}</p></>}<div className="timeline-ends" dir="ltr"><span>{buckets[0]?.start}</span><span>{t("Scale 0–{max}", { max })}</span><span>{buckets.at(-1)?.start}</span></div>
      <details className="timeline-values"><summary>{t("Show exact values")}</summary><div className="timeline-table-wrap"><table><caption>{t("Workforce timeline, bucket start dates in UTC")}</caption><thead><tr><th scope="col">{t("Start")}</th><th scope="col">{t("Headcount")}</th><th scope="col">{t("Promotions")}</th><th scope="col">{t("Salary increments")}</th></tr></thead><tbody>{buckets.map((row) => <tr key={row.start}><th scope="row">{row.start}</th><td>{row.headcount}</td><td>{row.promotions}</td><td>{row.increments}</td></tr>)}</tbody></table></div></details></>}
    <p className="timeline-note">{t("Headcount uses employees active now and their join dates, as in the desktop timeline; it is not a reconstruction of past employment status. Promotion and increment counts use recorded event dates. The current bucket can include future-dated records through its end.")}</p>
  </section>;
}
