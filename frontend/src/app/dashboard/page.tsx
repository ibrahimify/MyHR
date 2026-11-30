"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Activity, Award, ChevronRight, RefreshCw, ShieldAlert, TrendingUp, UsersRound } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { RequireAuth } from "@/components/auth-provider";
import { apiRequest } from "@/lib/api";

type Dashboard = { total_employees: number; active_employees: number; active_sanctions: number; commendations_this_year: number; eligible_promotions: number; increments_due: number; departments: { name: string; count: number }[]; upcoming: { name: string; current_title: string; months_remaining: number }[]; recent_activity: { action: string; description: string; actor: string | null; date: string }[] };

export default function DashboardPage() { return <RequireAuth><DashboardWorkspace /></RequireAuth>; }
function DashboardWorkspace() {
  const [data, setData] = useState<Dashboard | null>(null); const [error, setError] = useState(""); const [loading, setLoading] = useState(true); const sequence = useRef(0);
  const load = useCallback(async () => { const id = ++sequence.current; setLoading(true); setError(""); try { const result = await apiRequest<Dashboard>("/api/dashboard"); if (id === sequence.current) setData(result); } catch (reason) { if (id === sequence.current) setError(reason instanceof Error ? reason.message : "Dashboard could not be loaded."); } finally { if (id === sequence.current) setLoading(false); } }, []);
  useEffect(() => { const timer = window.setTimeout(() => void load(), 0); const requests = sequence; return () => { window.clearTimeout(timer); requests.current++; }; }, [load]);
  return <AppShell activePath="/dashboard"><header className="page-header"><div><p className="breadcrumb">Overview <ChevronRight size={13} /> Dashboard</p><h1>Dashboard</h1><p>A current view of your workforce and the decisions awaiting review.</p></div><div className="header-actions"><Link className="button button-secondary" href="/reports">Yearly reports</Link><button className="button button-secondary" disabled={loading} onClick={() => void load()}><RefreshCw size={16} />Refresh</button></div></header>
    {error && <p role="alert">{error} <button className="button button-secondary" onClick={() => void load()}>Retry</button></p>}{loading && !data && <p role="status">Loading dashboard...</p>}
    {data && <><section className="dashboard-metrics" aria-label="Workforce overview"><Metric icon={<UsersRound size={19} />} value={data.total_employees} label="Employees" detail={`${data.active_employees} active`} /><Metric icon={<TrendingUp size={19} />} value={data.eligible_promotions} label="Eligible for promotion" detail={`${data.increments_due} annual increments due`} /><Metric icon={<Award size={19} />} value={data.commendations_this_year} label="Commendations" detail="Issued this calendar year" /><Metric icon={<ShieldAlert size={19} />} value={data.active_sanctions} label="Active sanctions" detail="Open disciplinary actions" /></section>
    <div className="dashboard-grid"><section className="dashboard-panel"><div className="dashboard-panel-heading"><div><h2>Workforce by unit</h2><p>Active employees</p></div><Link href="/org-hierarchy">View hierarchy</Link></div>{data.departments.length ? <div className="dashboard-bars">{data.departments.map((row) => <div key={row.name}><div><span>{row.name}</span><b>{row.count}</b></div><i><span style={{ width: `${Math.max(3, row.count / Math.max(...data.departments.map((entry) => entry.count)) * 100)}%` }} /></i></div>)}</div> : <p>No active employees to display.</p>}</section>
    <section className="dashboard-panel"><div className="dashboard-panel-heading"><div><h2>Progression queue</h2><p>Within the next 12 months</p></div><Link href="/promotions">Review progression</Link></div>{data.upcoming.length ? data.upcoming.map((row, index) => <div className="dashboard-row" key={`${row.name}-${index}`}><span><b>{row.name}</b><small>{row.current_title}</small></span><b>{row.months_remaining === 0 ? "Eligible" : `${row.months_remaining} mo`}</b></div>) : <p>No upcoming progression records.</p>}</section>
    <section className="dashboard-panel dashboard-activity"><div className="dashboard-panel-heading"><div><h2>Recent activity</h2><p>Latest five recorded actions</p></div><Activity size={18} /></div>{data.recent_activity.length ? data.recent_activity.map((row, index) => <div className="dashboard-row" key={`${row.date}-${index}`}><span><b>{row.description || row.action}</b><small>{row.actor || "System"} · {row.date.slice(0, 10)}</small></span></div>) : <p>No activity recorded yet.</p>}</section></div></>}
  </AppShell>;
}
function Metric({ icon, value, label, detail }: { icon: React.ReactNode; value: number; label: string; detail: string }) { return <div className="dashboard-metric"><span>{icon}</span><div><small>{label}</small><b>{value}</b><small>{detail}</small></div></div>; }
