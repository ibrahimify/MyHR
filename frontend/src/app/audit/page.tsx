"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { RequireAuth } from "@/components/auth-provider";
import { useLanguage } from "@/components/language-provider";
import { apiDownload, apiRequest } from "@/lib/api";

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
    <header className="page-header"><div><p className="breadcrumb">{t("Compliance / Audit log")}</p><h1>{t("Audit log")}</h1><p>{t("Inspect recorded actions and their before and after snapshots.")}</p></div></header>
    {error && <p role="alert">{t(error)}</p>}
    {!denied && overview && <section className="recognition-history" aria-label={t("Organization audit statistics")}><div className="audit-actions"><p>{t("{count} total events", { count: overview.total })}</p><p>{t("{count} today", { count: overview.today })}</p><p>{t("{count} in the last 7 days", { count: overview.last_7 })}</p><p>{t("Most active: {actor}", { actor: overview.most_active || t("No activity") })}</p></div></section>}
    {!denied && <form className="recognition-history recognition-toolbar" onSubmit={search}>
      <label>{t("Search events")}<input name="search" maxLength={200} placeholder={t("Action, description or target")} /></label>
      <label>{t("Category")}<select name="category"><option value="">{t("All categories")}</option>{["employee", "promotion", "commendation", "sanction", "import", "settings", "hierarchy", "salary", "other"].map((item) => <option key={item} value={item}>{t(item)}</option>)}</select></label>
      <label>{t("Actor username")}<input name="actor" maxLength={100} list="audit-actors" /><datalist id="audit-actors">{overview?.actors.map((value) => <option key={value} value={value} />)}</datalist></label>
      <label>{t("Target table")}<input name="target" maxLength={100} list="audit-targets" /><datalist id="audit-targets">{overview?.targets.map((value) => <option key={value} value={value} />)}</datalist></label>
      <label>{t("Date range")}<select name="date_range"><option value="all">{t("All dates")}</option><option value="today">{t("Today")}</option><option value="last_7">{t("Last 7 days")}</option><option value="last_30">{t("Last 30 days")}</option><option value="this_year">{t("This year")}</option></select></label>
      <label>{t("From")}<input type="date" name="start" /></label><label>{t("Through")}<input type="date" name="end" /></label>
      <button className="button button-primary" disabled={loading}>{t("Search")}</button>
    </form>}
    {loading && <p role="status">{t("Loading audit events...")}</p>}
    {data && <section className="recognition-history">
      <div className="dashboard-panel-heading"><p>{t("{count} matching events · Page {page}", { count: data.total, page })}</p><div className="audit-actions"><button className="button button-secondary" disabled={loading || downloading} onClick={() => void download("csv")}>{t("Export CSV")}</button><button className="button button-secondary" disabled={loading || downloading} onClick={() => void download("pdf")}>{t("Export PDF")}</button></div></div>
      <p>{t("Exports include all matching events. Secret fields are redacted; unreadable legacy snapshots are withheld. PDF embeds Latin, Arabic and CJK fonts; unsupported characters appear as Unicode code points. CSV preserves the original text. Times are UTC.")}</p>
      {!data.items.length && <p>{t("No matching audit events.")}</p>}
      <div className="audit-events">{data.items.map((item) => <article key={item.id} className="audit-event"><div><small>{item.timestamp?.replace("T", " ")} · {item.actor}</small><h2>{item.action}</h2><p>{item.description}</p><small>{item.target_table} #{item.target_id} · {item.category}</small></div><button className="button button-secondary" onClick={() => void inspect(item.id)} aria-label={t("Inspect event {id}", { id: item.id })}>{t("Inspect")}</button></article>)}</div>
      <nav className="audit-actions" aria-label={t("Audit pages")}><button className="button button-secondary" disabled={page === 1 || loading} onClick={() => changePage(page - 1)}>{t("Previous")}</button><button className="button button-secondary" disabled={page * data.page_size >= data.total || loading} onClick={() => changePage(page + 1)}>{t("Next")}</button></nav>
    </section>}
    {detail && <section className="recognition-history report-preview" aria-label={t("Event snapshots")}><div className="dashboard-panel-heading"><h2>{t("Event #{id} · {action}", { id: detail.id, action: detail.action })}</h2><button className="button button-secondary" onClick={() => setDetail(null)}>{t("Close snapshots")}</button></div><p>{detail.actor_name || detail.actor} · {detail.description}</p><div className="audit-snapshots">{(["before", "after"] as const).map((key) => <div key={key}><h3>{t(key === "before" ? "Before" : "After")}</h3><pre dir="ltr">{JSON.stringify(detail[key] ?? null, null, 2)}</pre></div>)}</div></section>}
  </AppShell>;
}
