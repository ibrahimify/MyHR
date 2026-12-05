"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { Activity, CalendarDays, Eye, ScrollText, UserCheck } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { RequireAuth } from "@/components/auth-provider";
import { useLanguage } from "@/components/language-provider";
import { apiDownload, apiRequest } from "@/lib/api";
import "./audit-parity.css";

type AuditEvent = { id: number; timestamp: string; actor: string; actor_name: string | null; action: string; category: string; target_table: string | null; target_id: number | null; description: string; before?: unknown; after?: unknown };
type Events = { items: AuditEvent[]; total: number; page: number; page_size: number };
type Overview = { total: number; today: number; last_7: number; most_active: string | null; actors: string[]; targets: string[] };

export default function AuditPage() { return <RequireAuth><AuditWorkspace /></RequireAuth>; }

function AuditWorkspace() {
  const { t, language } = useLanguage();
  const [params, setParams] = useState("");
  const [page, setPage] = useState(1);
  const [data, setData] = useState<Events | null>(null);
  const [overview, setOverview] = useState<Overview | null>(null);
  const [detail, setDetail] = useState<AuditEvent | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [denied, setDenied] = useState(false);
  const inspection = useRef<AbortController | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    apiRequest<Overview>("/api/audit/metadata", { signal: controller.signal })
      .then((result) => { if (!controller.signal.aborted) setOverview(result); })
      .catch(() => { /* The event request supplies authorization/error feedback. */ });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    inspection.current?.abort();
    apiRequest<Events>(`/api/audit?${params}&page=${page}`, { signal: controller.signal })
      .then((result) => { if (!controller.signal.aborted) { setData(result); setDenied(false); } })
      .catch((reason) => { if (!controller.signal.aborted) { setError(reason instanceof Error ? reason.message : "Audit events could not be loaded."); setDenied(true); } })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => { controller.abort(); inspection.current?.abort(); };
  }, [params, page]);

  function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const query = new URLSearchParams();
    new FormData(event.currentTarget).forEach((value, key) => { if (value) query.set(key, String(value)); });
    if (params === query.toString() && page === 1) return;
    reset(); setPage(1); setParams(query.toString());
  }

  function reset() { setLoading(true); setData(null); setDetail(null); setError(""); inspection.current?.abort(); }

  function changePage(value: number) { reset(); setPage(value); }

  async function inspect(id: number) {
    inspection.current?.abort();
    const controller = new AbortController(); inspection.current = controller;
    setDetail(null); setError("");
    try { const result = await apiRequest<AuditEvent>(`/api/audit/${id}`, { signal: controller.signal }); if (!controller.signal.aborted) setDetail(result); }
    catch (reason) { if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : "Event could not be loaded."); }
  }

  async function download(format: "csv" | "pdf") {
    if (downloading) return;
    setDownloading(true); setError("");
    try {
      const blob = await apiDownload(`/api/audit/export?${params}&format=${format}&language=${language}`);
      const url = URL.createObjectURL(blob); const link = document.createElement("a");
      link.href = url; link.download = `myhr-audit.${format}`; link.click(); window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Export failed."); }
    finally { setDownloading(false); }
  }

  return <AppShell activePath="/audit">
    <div className="audit-page">
    <header className="page-header"><div><h1>{t("Audit Log")}</h1><p>{t("Complete record of all system activities and changes.")}</p></div></header>
    {error && <p role="alert">{t(error)}</p>}
    {!denied && overview && <section className="audit-stats" aria-label={t("Organization audit statistics")}>
      <article className="audit-stat"><span className="stat-icon tone-total" aria-hidden="true"><ScrollText size={22} /></span><div className="stat-copy"><span className="stat-value">{overview.total}</span><span className="stat-label">{t("Total Logs")}</span></div></article>
      <article className="audit-stat"><span className="stat-icon tone-today" aria-hidden="true"><Activity size={22} /></span><div className="stat-copy"><span className="stat-value">{overview.today}</span><span className="stat-label">{t("Today's Activities")}</span></div></article>
      <article className="audit-stat"><span className="stat-icon tone-week" aria-hidden="true"><CalendarDays size={22} /></span><div className="stat-copy"><span className="stat-value">{overview.last_7}</span><span className="stat-label">{t("This Week")}</span></div></article>
      <article className="audit-stat"><span className="stat-icon tone-user" aria-hidden="true"><UserCheck size={22} /></span><div className="stat-copy"><span className="stat-value stat-value-text" title={overview.most_active || t("No activity")}>{overview.most_active || t("No activity")}</span><span className="stat-label">{t("Most Active User")}</span></div></article>
    </section>}
    {!denied && <form className="audit-filter-card" onSubmit={search}>
      <div className="audit-filter-row1">
        <label className="audit-search">{t("Search events")}<input name="search" maxLength={200} placeholder={t("Action, description or target")} /></label>
        <button className="button button-primary" disabled={loading}>{t("Search")}</button>
        <button type="button" className="button button-secondary" disabled={loading || downloading || !data} onClick={() => void download("csv")}>{t("Export CSV")}</button>
        <button type="button" className="button button-secondary" disabled={loading || downloading || !data} onClick={() => void download("pdf")}>{t("Export PDF")}</button>
      </div>
      <div className="audit-filter-row2">
        <label>{t("Category")}<select name="category"><option value="">{t("All categories")}</option>{["employee", "promotion", "commendation", "sanction", "import", "settings", "hierarchy", "salary", "other"].map((item) => <option key={item} value={item}>{t(item)}</option>)}</select></label>
        <label>{t("Target table")}<input name="target" maxLength={100} list="audit-targets" /><datalist id="audit-targets">{overview?.targets.map((value) => <option key={value} value={value} />)}</datalist></label>
        <label>{t("Date range")}<select name="date_range"><option value="all">{t("All dates")}</option><option value="today">{t("Today")}</option><option value="last_7">{t("Last 7 days")}</option><option value="last_30">{t("Last 30 days")}</option><option value="this_year">{t("This year")}</option></select></label>
        <label>{t("Actor username")}<input name="actor" maxLength={100} list="audit-actors" /><datalist id="audit-actors">{overview?.actors.map((value) => <option key={value} value={value} />)}</datalist></label>
      </div>
    </form>}
    {loading && <p role="status">{t("Loading audit events...")}</p>}
    {data && <section className="audit-table-card">
      <div className="audit-table-head"><p>{t("{count} matching events · Page {page}", { count: data.total, page })}</p></div>
      <p className="audit-note">{t("Exports include all matching events. Secret fields are redacted; unreadable legacy snapshots are withheld. PDF embeds Latin, Arabic and CJK fonts; unsupported characters appear as Unicode code points. CSV preserves the original text. Times are UTC.")}</p>
      <div className="audit-events desktop-table-wrap">
        {!data.items.length && <p style={{ padding: "18px" }}>{t("No matching audit events.")}</p>}
        {!!data.items.length && <table className="desktop-table"><thead><tr><th>{t("Timestamp")}</th><th>{t("User")}</th><th>{t("Action")}</th><th>{t("Target")}</th><th>{t("Details")}</th><th>{t("Category")}</th><th>{t("View")}</th></tr></thead>
          <tbody>{data.items.map((item) => <tr key={item.id}>
            <td style={{ whiteSpace: "nowrap" }} dir="ltr">{item.timestamp?.replace("T", " ")}</td>
            <td>{item.actor_name || item.actor}</td>
            <td style={{ fontWeight: 600 }}>{item.action}</td>
            <td style={{ whiteSpace: "nowrap" }}>{item.target_table ? `${item.target_table} #${item.target_id}` : "—"}</td>
            <td style={{ maxWidth: "320px", overflowWrap: "anywhere" }}>{item.description}</td>
            <td><span className="desktop-badge muted">{t(item.category)}</span></td>
            <td><button className="icon-button" onClick={() => void inspect(item.id)} aria-label={t("Inspect event {id}", { id: item.id })}><Eye size={18} /></button></td>
          </tr>)}</tbody></table>}
      </div>
      <nav className="desktop-pager" aria-label={t("Audit pages")}><button className="button button-secondary" disabled={page === 1 || loading} onClick={() => changePage(page - 1)}>{t("Previous")}</button><button className="button button-secondary" disabled={page * data.page_size >= data.total || loading} onClick={() => changePage(page + 1)}>{t("Next")}</button></nav>
    </section>}
    {data && <div className="desktop-info-box audit-info-box"><h3>{t("Audit Log Information")}</h3><p>{t("All administrative and HR actions are recorded immutably with before and after snapshots. Secret fields are redacted and times are shown in UTC.")}</p></div>}
    {detail && <section className="audit-detail-panel" aria-label={t("Event snapshots")}>
      <div className="modal-head"><div><h2>{t("Event #{id} · {action}", { id: detail.id, action: detail.action })}</h2><p>{detail.actor_name || detail.actor} · {detail.description}</p></div><button className="button button-secondary" onClick={() => setDetail(null)}>{t("Close snapshots")}</button></div>
      <div className="modal-body"><div className="audit-snapshots">{(["before", "after"] as const).map((key) => <div key={key}><h3>{t(key === "before" ? "Before" : "After")}</h3><pre dir="ltr">{JSON.stringify(detail[key] ?? null, null, 2)}</pre></div>)}</div></div>
    </section>}
    </div>
  </AppShell>;
}
