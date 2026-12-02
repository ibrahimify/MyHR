"use client";

import { useEffect, useState } from "react";
import { useLanguage } from "@/components/language-provider";
import { apiRequest } from "@/lib/api";

type HistoryItem = {
  id: number; kind: "promotion" | "increment"; occurred_at: string;
  name: string; employee_ref: string; notes: string | null; approved_by: string | null;
  from_title: string | null; to_title: string | null; salary_before: number | null; salary_after: number | null;
};
type HistoryPage = { items: HistoryItem[]; total: number; page: number; page_size: number };

export function ProgressionHistory({ search }: { search: string }) {
  const { t } = useLanguage();
  const [page, setPage] = useState(1);
  const [revision, setRevision] = useState(0);
  const [result, setResult] = useState<HistoryPage | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      setLoading(true); setError("");
      const params = new URLSearchParams({ page: String(page), page_size: "25", search });
      apiRequest<HistoryPage>(`/api/progression/history?${params}`, { signal: controller.signal })
        .then(value => { if (!controller.signal.aborted) setResult(value); })
        .catch(reason => { if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : "Progression history could not be loaded."); })
        .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    }, search ? 250 : 0);
    return () => { controller.abort(); window.clearTimeout(timer); };
  }, [page, search, revision]);
  const pages = Math.max(1, Math.ceil((result?.total ?? 0) / 25));
  return <section aria-label={t("Progression history")}>
    {error ? <div role="alert">{t(error)} <button className="button button-secondary" onClick={() => setRevision(value => value + 1)}>{t("Retry")}</button></div>
      : loading ? <p role="status">{t("Loading progression history...")}</p>
      : <><p>{t("{count} progression events", { count: result?.total ?? 0 })}</p>
        <div className="recognition-records">{result?.items.map(row => <article className="recognition-record" key={`${row.kind}-${row.id}`}>
          <small><bdi>{row.occurred_at.slice(0, 10)}</bdi> · {t(row.kind)}</small>
          <h2>{row.name}</h2><p><bdi>{row.employee_ref}</bdi></p>
          <p>{row.kind === "promotion" ? row.from_title && row.to_title ? t("{from} to {to}", { from: row.from_title, to: row.to_title }) : t("Unavailable title") : t("{before} to {after}", { before: row.salary_before ?? "", after: row.salary_after ?? "" })}</p>
          <p>{t("Approved by: {name}", { name: row.approved_by ?? t("Unavailable approver") })}</p>
          {row.notes && <p>{row.notes}</p>}
        </article>)}</div>
        {!result?.items.length && <p>{t("No matching progression events.")}</p>}
      </>}
    <nav className="pagination" aria-label={t("Progression history pages")}>
      <button className="button button-secondary" disabled={loading || page <= 1} onClick={() => { setLoading(true); setPage(value => value - 1); }}>{t("Previous")}</button>
      <span>{t("Page {page} of {pages}", { page, pages })}</span>
      <button className="button button-secondary" disabled={loading || Boolean(error) || page >= pages} onClick={() => { setLoading(true); setPage(value => value + 1); }}>{t("Next")}</button>
    </nav>
  </section>;
}
