"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Activity, Award, ChevronRight, ClipboardList, RefreshCw, ShieldAlert, TrendingUp, UsersRound } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { RequireAuth } from "@/components/auth-provider";
import { useLanguage } from "@/components/language-provider";
import { apiRequest } from "@/lib/api";
import { DashboardAnalytics } from "./dashboard-analytics";

type Dashboard = { total_employees: number; active_employees: number; active_sanctions: number; commendations_this_year: number; eligible_promotions: number; increments_due: number; departments: { name: string; count: number }[]; upcoming: { name: string; current_title: string; months_remaining: number }[]; recent_activity: { action: string; description: string; actor: string | null; date: string }[] };

export default function DashboardPage() { return <RequireAuth><DashboardWorkspace /></RequireAuth>; }
function DashboardWorkspace() {
  const { t } = useLanguage();
  const [data, setData] = useState<Dashboard | null>(null); const [error, setError] = useState(""); const [loading, setLoading] = useState(true); const sequence = useRef(0);
  const load = useCallback(async () => { const id = ++sequence.current; setLoading(true); setError(""); try { const result = await apiRequest<Dashboard>("/api/dashboard"); if (id === sequence.current) setData(result); } catch (reason) { if (id === sequence.current) setError(reason instanceof Error ? reason.message : "Dashboard could not be loaded."); } finally { if (id === sequence.current) setLoading(false); } }, []);
  useEffect(() => { const timer = window.setTimeout(() => void load(), 0); const requests = sequence; return () => { window.clearTimeout(timer); requests.current++; }; }, [load]);
  return <AppShell activePath="/dashboard"><header className="page-header"><div><p className="breadcrumb">{t("Overview")} <ChevronRight size={13} /> {t("Dashboard")}</p><h1>{t("Dashboard")}</h1><p>{t("A current view of your workforce and the decisions awaiting review.")}</p></div><div className="header-actions"><Link className="button button-secondary" href="/reports"><ClipboardList size={16} aria-hidden="true" />{t("Yearly reports")}</Link><button className="button button-secondary" disabled={loading} onClick={() => void load()}><RefreshCw size={16} />{t("Refresh")}</button></div></header>
    {error && <p role="alert">{t(error)} <button className="button button-secondary" onClick={() => void load()}>{t("Retry")}</button></p>}{loading && !data && <p role="status">{t("Loading dashboard...")}</p>}
    {data && <><section className="dashboard-metrics" aria-label={t("Workforce overview")}><Metric icon={<UsersRound size={19} />} value={data.total_employees} label="Employees" detail={t("{count} active", { count: data.active_employees })} /><Metric icon={<TrendingUp size={19} />} value={data.eligible_promotions} label="Eligible for promotion" detail={t("{count} annual increments due", { count: data.increments_due })} /><Metric icon={<Award size={19} />} value={data.commendations_this_year} label="Commendations" detail="Issued this calendar year" /><Metric icon={<ShieldAlert size={19} />} value={data.active_sanctions} label="Active sanctions" detail="Open disciplinary actions" /></section>
    <TimelinePanel />
    <DashboardAnalytics />
    <div className="dashboard-grid"><section className="dashboard-panel"><div className="dashboard-panel-heading"><div><h2>{t("Workforce by unit")}</h2><p>{t("Active employees")}</p></div><Link href="/org-hierarchy">{t("View hierarchy")}</Link></div>{data.departments.length ? <div className="dashboard-bars">{data.departments.map((row) => <div key={row.name}><div><span>{row.name}</span><b>{row.count}</b></div><i><span style={{ width: `${Math.max(3, row.count / Math.max(...data.departments.map((entry) => entry.count)) * 100)}%` }} /></i></div>)}</div> : <p>{t("No active employees to display.")}</p>}</section>
    <section className="dashboard-panel"><div className="dashboard-panel-heading"><div><h2>{t("Progression queue")}</h2><p>{t("Within the next 12 months")}</p></div><Link href="/promotions">{t("Review progression")}</Link></div>{data.upcoming.length ? data.upcoming.map((row, index) => <div className="dashboard-row" key={`${row.name}-${index}`}><span><b>{row.name}</b><small>{row.current_title}</small></span><b>{row.months_remaining === 0 ? t("Eligible") : t("{count} mo", { count: row.months_remaining })}</b></div>) : <p>{t("No upcoming progression records.")}</p>}</section>
    <section className="dashboard-panel dashboard-activity"><div className="dashboard-panel-heading"><div><h2>{t("Recent activity")}</h2><p>{t("Latest five recorded actions")}</p></div><Activity size={18} /></div>{data.recent_activity.length ? data.recent_activity.map((row, index) => <div className="dashboard-row" key={`${row.date}-${index}`}><span><b>{row.description || row.action}</b><small>{row.actor || t("System")} · {row.date.slice(0, 10)}</small></span></div>) : <p>{t("No activity recorded yet.")}</p>}</section></div></>}
  </AppShell>;
}
function Metric({ icon, value, label, detail }: { icon: React.ReactNode; value: number; label: string; detail: string }) { const { t } = useLanguage(); return <div className="dashboard-metric"><span>{icon}</span><div><small>{t(label)}</small><b>{value}</b><small>{t(detail)}</small></div></div>; }

type Period = "week" | "month" | "year" | "ytd";
type Measure = "headcount" | "promotions" | "increments";
type Bucket = { start: string; end_exclusive: string; headcount: number; promotions: number; increments: number };
const measureNames: Record<Measure, string> = { headcount: "Headcount", promotions: "Promotions", increments: "Salary increments" };

function TimelinePanel() {
  const { t } = useLanguage();
  const [period, setPeriod] = useState<Period>("month");
  const [measure, setMeasure] = useState<Measure>("headcount");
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
  const max = Math.max(1, ...(buckets ?? []).map((row) => row[measure]));
  const points = (buckets ?? []).map((row, index, rows) => `${rows.length === 1 ? 320 : 24 + index * 592 / (rows.length - 1)},${176 - row[measure] / max * 144}`).join(" ");
  return <section className="dashboard-panel dashboard-timeline" aria-labelledby="timeline-title">
    <div className="dashboard-panel-heading"><div><h2 id="timeline-title">{t("Workforce timeline")}</h2><p>{t("Track staffing and progression over time")}</p></div>
      <div className="timeline-controls"><label>{t("Period")}<select value={period} onChange={(event) => { sequence.current++; setBuckets(null); setLoading(true); setPeriod(event.target.value as Period); }}><option value="week">{t("Last 7 days")}</option><option value="month">{t("Last 28 days")}</option><option value="year">{t("Last 12 months")}</option><option value="ytd">{t("Year to date")}</option></select></label>
        <label>{t("Measure")}<select value={measure} onChange={(event) => setMeasure(event.target.value as Measure)}><option value="headcount">{t("Headcount")}</option><option value="promotions">{t("Promotions")}</option><option value="increments">{t("Salary increments")}</option></select></label></div></div>
    {loading && <p role="status">{t("Loading timeline...")}</p>}
    {error && <p role="alert">{t(error)} <button className="button button-secondary" onClick={() => void load()}>{t("Retry")}</button></p>}
    {!loading && !error && buckets && <><svg className="timeline-chart" viewBox="0 0 640 200" preserveAspectRatio="none" role="img" aria-label={t("{measure} over the selected period; exact values are in the table below", { measure: t(measureNames[measure]) })}><line x1="24" y1="176" x2="616" y2="176" /><line x1="24" y1="104" x2="616" y2="104" /><line x1="24" y1="32" x2="616" y2="32" /><polyline points={points} /></svg>
      <div className="timeline-ends" dir="ltr"><span>{buckets[0]?.start}</span><span>{t("Scale 0–{max}", { max })}</span><span>{buckets.at(-1)?.start}</span></div>
      <details className="timeline-values"><summary>{t("Show exact values")}</summary><div className="timeline-table-wrap"><table><caption>{t("Workforce timeline, bucket start dates in UTC")}</caption><thead><tr><th scope="col">{t("Start")}</th><th scope="col">{t("Headcount")}</th><th scope="col">{t("Promotions")}</th><th scope="col">{t("Salary increments")}</th></tr></thead><tbody>{buckets.map((row) => <tr key={row.start}><th scope="row">{row.start}</th><td>{row.headcount}</td><td>{row.promotions}</td><td>{row.increments}</td></tr>)}</tbody></table></div></details></>}
    <p className="timeline-note">{t("Headcount uses employees active now and their join dates, as in the desktop timeline; it is not a reconstruction of past employment status. Promotion and increment counts use recorded event dates. The current bucket can include future-dated records through its end.")}</p>
  </section>;
}
