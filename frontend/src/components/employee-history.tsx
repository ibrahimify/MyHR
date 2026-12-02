"use client";
import { useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";

type History = { total: number; items: { id: number; occurred_at: string; heading: string; detail: string; notes: string | null }[] };
export function EmployeeHistory({ employeeId, kind }: { employeeId: number; kind: "promotions" | "commendations" | "sanctions" }) {
  const [history, setHistory] = useState<History>({ total: 0, items: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    apiRequest<History>(`/api/employees/${employeeId}/history/${kind}?page=${page}`, { signal: controller.signal })
      .then(setHistory).catch(reason => { if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : "History could not be loaded."); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [employeeId, kind, page, revision]);
  return <section className="contact-section" aria-label={`${kind} history`}>
    <h3>{kind === "promotions" ? "Promotion history" : kind === "commendations" ? "Commendations" : "Sanctions"}</h3>
    {loading && <p role="status">Loading history…</p>}
    {error && <div role="alert"><p>{error}</p><button className="button button-secondary" onClick={() => { setError(""); setLoading(true); setRevision(value => value + 1); }}>Retry history</button></div>}
    {!loading && !error && <>
      {history.items.length === 0 && <p>No {kind} recorded.</p>}
      <ol className="employee-history-list">{history.items.map(item => <li key={item.id}>
        <time dateTime={item.occurred_at}>{item.occurred_at.slice(0, 10)}</time>
        <h4>{item.heading}</h4><p>{item.detail}</p>{item.notes && <p className="history-notes">{item.notes}</p>}
      </li>)}</ol>
      {history.total > 25 && <nav aria-label={`${kind} history pages`} className="header-actions">
        <button className="button button-secondary" disabled={page === 1} onClick={() => { setLoading(true); setPage(value => value - 1); }}>Previous history</button>
        <span>Page {page} of {Math.ceil(history.total / 25)}</span>
        <button className="button button-secondary" disabled={page * 25 >= history.total} onClick={() => { setLoading(true); setPage(value => value + 1); }}>Next history</button>
      </nav>}
    </>}
  </section>;
}
