"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useLanguage } from "@/components/language-provider";
import { apiRequest } from "@/lib/api";

type Period = "week" | "month" | "year" | "ytd" | "custom";
type Level = "division" | "department" | "unit" | "team";
type Trend = { buckets: { start: string; end_exclusive: string; count: number }[] };
type Distribution = { items: { name: string; count: number }[] };

export function DashboardAnalytics() {
  return <div className="dashboard-grid dashboard-primary-charts"><OrganizationDistribution /><PromotionTrend /></div>;
}

function PromotionTrend() {
  const { t } = useLanguage();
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
  const coordinates = (data?.buckets ?? []).map((row, index, rows) => ({
    x: rows.length === 1 ? 320 : 24 + index * 592 / (rows.length - 1),
    y: 176 - row.count / max * 144,
  }));
  return <section className="dashboard-panel dashboard-promotion-trend" aria-labelledby="promotion-trend-title">
    <div className="dashboard-panel-heading"><div><h2 id="promotion-trend-title">{t("Promotion trend")}</h2><p>{t("Recorded promotions over time")}</p></div></div>
    <form className="timeline-controls" onSubmit={(event) => { event.preventDefault(); sequence.current++; setData(null); setLoading(true); const params = new URLSearchParams({ period }); if (period === "custom") { params.set("start", start); params.set("end", end); } const next = params.toString(); if (next === query) void load(); else setQuery(next); }}>
      <label>{t("Trend period")}<select value={period} onChange={(event) => setPeriod(event.target.value as Period)}><option value="week">{t("Last 7 days")}</option><option value="month">{t("Last 30 days")}</option><option value="year">{t("Since the same month last year")}</option><option value="ytd">{t("Year to date")}</option><option value="custom">{t("Custom dates")}</option></select></label>
      {period === "custom" && <><label>{t("Start date")}<input type="date" required value={start} onChange={(event) => setStart(event.target.value)} /></label><label>{t("End date")}<input type="date" required min={start || undefined} value={end} onChange={(event) => setEnd(event.target.value)} /></label></>}
      <button className="button button-secondary" type="submit">{t("Apply")}</button>
    </form>
    {period === "custom" && <p className="timeline-note">{t("Dates are inclusive; select up to 366 days.")}</p>}
    <p className="timeline-note">{t("Preset periods count events up to the current UTC time. Custom dates include the full end date.")}</p>
    {loading && <p role="status">{t("Loading promotion trend...")}</p>}
    {error && <p role="alert">{t(error)} <button className="button button-secondary" onClick={() => void load()}>{t("Retry")}</button></p>}
    {!loading && data && <><svg className="timeline-chart promotion-line-chart" viewBox="0 0 640 200" preserveAspectRatio="none" role="img" aria-label={t("Promotion counts")}><line x1="24" y1="176" x2="616" y2="176" /><line x1="24" y1="104" x2="616" y2="104" /><line x1="24" y1="32" x2="616" y2="32" /><polyline points={coordinates.map(point => `${point.x},${point.y}`).join(" ")} />{coordinates.map((point, index) => <circle key={data.buckets[index].start} cx={point.x} cy={point.y} r="4" />)}</svg><div className="timeline-ends" dir="ltr"><span>{data.buckets[0]?.start}</span><span>{t("Scale 0–{max}", { max })}</span><span>{data.buckets.at(-1)?.start}</span></div><details className="timeline-values"><summary>{t("Show promotion values")}</summary><div className="timeline-table-wrap"><table><caption>{t("Promotion counts by UTC date interval")}</caption><thead><tr><th scope="col">{t("Start")}</th><th scope="col">{t("End (exclusive)")}</th><th scope="col">{t("Promotions")}</th></tr></thead><tbody>{data.buckets.map((row) => <tr key={row.start}><th scope="row">{row.start}</th><td>{row.end_exclusive}</td><td>{row.count}</td></tr>)}</tbody></table></div></details></>}
  </section>;
}

function OrganizationDistribution() {
  const { t } = useLanguage();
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
  return <section className="dashboard-panel dashboard-distribution" aria-labelledby="distribution-title"><div className="dashboard-panel-heading"><div><h2 id="distribution-title">{t("Employees by organization level")}</h2><p>{t("Active employees")}</p></div><div className="timeline-controls"><label>{t("Organization level")}<select value={level} onChange={(event) => { sequence.current++; setData(null); setLoading(true); setLevel(event.target.value as Level); }}><option value="division">{t("Division")}</option><option value="department">{t("Department")}</option><option value="unit">{t("Unit")}</option><option value="team">{t("Team")}</option></select></label></div></div>
    {loading && <p role="status">{t("Loading distribution...")}</p>}{error && <p role="alert">{t(error)} <button className="button button-secondary" onClick={() => void load()}>{t("Retry")}</button></p>}
    {!loading && data && (data.items.length ? <div className="dashboard-bars">{data.items.map((row, index) => <div key={`${row.name}-${index}`}><div><span>{row.name}</span><b>{row.count}</b></div><i><span style={{ width: `${row.count / max * 100}%` }} /></i></div>)}</div> : <p>{t("No active employees to display.")}</p>)}
  </section>;
}
