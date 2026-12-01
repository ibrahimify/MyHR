"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { apiRequest } from "@/lib/api";

type Period = "week" | "month" | "year" | "ytd" | "custom";
type Level = "division" | "department" | "unit" | "team";
type Trend = { buckets: { start: string; end_exclusive: string; count: number }[] };
type Distribution = { items: { name: string; count: number }[] };

export function DashboardAnalytics() {
  return <div className="dashboard-grid"><PromotionTrend /><OrganizationDistribution /></div>;
}

function PromotionTrend() {
  const [period, setPeriod] = useState<Period>("ytd");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [query, setQuery] = useState("period=ytd");
  const [data, setData] = useState<Trend | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const sequence = useRef(0);
  const load = useCallback(async () => {
    const id = ++sequence.current; setLoading(true); setError("");
    try { const result = await apiRequest<Trend>(`/api/dashboard/promotion-trend?${query}`); if (id === sequence.current) setData(result); }
    catch (reason) { if (id === sequence.current) { setData(null); setError(reason instanceof Error ? reason.message : "Promotion trend could not be loaded."); } }
    finally { if (id === sequence.current) setLoading(false); }
  }, [query]);
  useEffect(() => { const timer = window.setTimeout(() => void load(), 0); const requests = sequence; return () => { window.clearTimeout(timer); requests.current++; }; }, [load]);
  const max = Math.max(1, ...(data?.buckets ?? []).map((row) => row.count));
  return <section className="dashboard-panel" aria-labelledby="promotion-trend-title">
    <div className="dashboard-panel-heading"><div><h2 id="promotion-trend-title">Promotion trend</h2><p>Recorded promotions over time</p></div></div>
    <form className="timeline-controls" onSubmit={(event) => { event.preventDefault(); sequence.current++; setData(null); setLoading(true); const params = new URLSearchParams({ period }); if (period === "custom") { params.set("start", start); params.set("end", end); } const next = params.toString(); if (next === query) void load(); else setQuery(next); }}>
      <label>Trend period<select value={period} onChange={(event) => setPeriod(event.target.value as Period)}><option value="week">Last 7 days</option><option value="month">Last 30 days</option><option value="year">Since the same month last year</option><option value="ytd">Year to date</option><option value="custom">Custom dates</option></select></label>
      {period === "custom" && <><label>Start date<input type="date" required value={start} onChange={(event) => setStart(event.target.value)} /></label><label>End date<input type="date" required min={start || undefined} value={end} onChange={(event) => setEnd(event.target.value)} /></label></>}
      <button className="button button-secondary" type="submit">Apply</button>
    </form>
    {period === "custom" && <p className="timeline-note">Dates are inclusive; select up to 366 days.</p>}
    <p className="timeline-note">Preset periods count events up to the current UTC time. Custom dates include the full end date.</p>
    {loading && <p role="status">Loading promotion trend...</p>}
    {error && <p role="alert">{error} <button className="button button-secondary" onClick={() => void load()}>Retry</button></p>}
    {!loading && data && <><div className="dashboard-bars" aria-label="Promotion counts">{data.buckets.map((row) => <div key={row.start}><div><span>{row.start}</span><b>{row.count}</b></div><i><span style={{ width: `${row.count / max * 100}%` }} /></i></div>)}</div><details className="timeline-values"><summary>Show promotion values</summary><div className="timeline-table-wrap"><table><caption>Promotion counts by UTC date interval</caption><thead><tr><th scope="col">Start</th><th scope="col">End (exclusive)</th><th scope="col">Promotions</th></tr></thead><tbody>{data.buckets.map((row) => <tr key={row.start}><th scope="row">{row.start}</th><td>{row.end_exclusive}</td><td>{row.count}</td></tr>)}</tbody></table></div></details></>}
  </section>;
}

function OrganizationDistribution() {
  const [level, setLevel] = useState<Level>("division");
  const [data, setData] = useState<Distribution | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const sequence = useRef(0);
  const load = useCallback(async () => {
    const id = ++sequence.current; setLoading(true); setError("");
    try { const result = await apiRequest<Distribution>(`/api/dashboard/organization-distribution?level=${level}`); if (id === sequence.current) setData(result); }
    catch (reason) { if (id === sequence.current) { setData(null); setError(reason instanceof Error ? reason.message : "Distribution could not be loaded."); } }
    finally { if (id === sequence.current) setLoading(false); }
  }, [level]);
  useEffect(() => { const timer = window.setTimeout(() => void load(), 0); const requests = sequence; return () => { window.clearTimeout(timer); requests.current++; }; }, [load]);
  const max = Math.max(1, ...(data?.items ?? []).map((row) => row.count));
  return <section className="dashboard-panel" aria-labelledby="distribution-title"><div className="dashboard-panel-heading"><div><h2 id="distribution-title">Employees by organization level</h2><p>Active employees</p></div><div className="timeline-controls"><label>Organization level<select value={level} onChange={(event) => { sequence.current++; setData(null); setLoading(true); setLevel(event.target.value as Level); }}><option value="division">Division</option><option value="department">Department</option><option value="unit">Unit</option><option value="team">Team</option></select></label></div></div>
    {loading && <p role="status">Loading distribution...</p>}{error && <p role="alert">{error} <button className="button button-secondary" onClick={() => void load()}>Retry</button></p>}
    {!loading && data && (data.items.length ? <div className="dashboard-bars">{data.items.map((row, index) => <div key={`${row.name}-${index}`}><div><span>{row.name}</span><b>{row.count}</b></div><i><span style={{ width: `${row.count / max * 100}%` }} /></i></div>)}</div> : <p>No active employees to display.</p>)}
  </section>;
}
