"use client";
import { useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";
import { useLanguage } from "@/components/language-provider";

type HistoryItem = {
  id: number; occurred_at: string; heading: string; detail: string; notes: string | null;
  from_title_name?: string | null; to_title_name?: string | null; basis?: string | null; months_taken?: number | null;
  title?: string | null; reference?: string | null; category?: number | null; months_impact?: number | null;
  sanction_type?: string | null; delay_months?: number | null; is_resolved?: boolean | null;
};
type History = { total: number; items: HistoryItem[] };
export function EmployeeHistory({ employeeId, kind }: { employeeId: number; kind: "promotions" | "commendations" | "sanctions" }) {
  const { t } = useLanguage();
  const [history, setHistory] = useState<History>({ total: 0, items: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  const [revision, setRevision] = useState(0);
  function display(item: HistoryItem) {
    if (kind === "promotions" && item.basis != null) {
      const heading = `${item.from_title_name ?? t("Unavailable title")} → ${item.to_title_name ?? t("Unavailable title")}`;
      const detail = t(item.basis.replaceAll("_", " ")) + (item.months_taken == null ? "" : ` · ${t("{count} months in role", { count: item.months_taken })}`);
      return { heading, detail };
    }
    if (kind === "commendations" && item.reference != null && item.category != null && item.months_impact != null) {
      return { heading: item.title ?? item.heading, detail: `${item.reference} · ${t("Category {category}", { category: item.category })} · ${t("{count} months credit", { count: item.months_impact })}` };
    }
    if (kind === "sanctions" && item.sanction_type != null && item.reference != null && item.delay_months != null && item.is_resolved != null) {
      return { heading: t(item.sanction_type.replaceAll("_", " ")), detail: `${item.reference} · ${t("{count} months delay", { count: item.delay_months })} · ${t(item.is_resolved ? "Resolved" : "Active")}` };
    }
    // Older servers provide composed descriptions; preserve them verbatim.
    return item;
  }
  useEffect(() => {
    const controller = new AbortController();
    apiRequest<History>(`/api/employees/${employeeId}/history/${kind}?page=${page}`, { signal: controller.signal })
      .then(setHistory).catch(reason => { if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : "History could not be loaded."); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [employeeId, kind, page, revision]);
  return <section className="contact-section" aria-label={t(`${kind} history`)}>
    <h3>{t(kind === "promotions" ? "Promotion history" : kind === "commendations" ? "Commendations" : "Sanctions")}</h3>
    {loading && <p role="status">{t("Loading history\u2026")}</p>}
    {error && <div role="alert"><p>{t(error)}</p><button className="button button-secondary" onClick={() => { setError(""); setLoading(true); setRevision(value => value + 1); }}>{t("Retry history")}</button></div>}
    {!loading && !error && <>
      {history.items.length === 0 && <p>{t(`No ${kind} recorded.`)}</p>}
      <ol className="employee-history-list">{history.items.map(item => <li key={item.id}>
        <time dateTime={item.occurred_at}>{item.occurred_at.slice(0, 10)}</time>
        <h4>{display(item).heading}</h4><p>{display(item).detail}</p>{item.notes && <p className="history-notes">{item.notes}</p>}
      </li>)}</ol>
      {history.total > 25 && <nav aria-label={t(`${kind} history pages`)} className="header-actions">
        <button className="button button-secondary" disabled={page === 1} onClick={() => { setLoading(true); setPage(value => value - 1); }}>{t("Previous history")}</button>
        <span>{t("Page {page} of {total}", { page, total: Math.ceil(history.total / 25) })}</span>
        <button className="button button-secondary" disabled={page * 25 >= history.total} onClick={() => { setLoading(true); setPage(value => value + 1); }}>{t("Next history")}</button>
      </nav>}
    </>}
  </section>;
}
