"use client";

import { FormEvent, useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";

type Review = {
  id: number; score: number; max_score: number; percentage: number; band: string;
  evaluation_date: string; review_type: string; review_period: string | null;
  goal_score: number | null; competency_score: number | null;
  conduct_score: number | null; teamwork_score: number | null; notes: string | null;
};
const dimensions = [
  ["goal_score", "Goals", 40], ["competency_score", "Competency", 30],
  ["conduct_score", "Conduct", 20], ["teamwork_score", "Teamwork", 10],
] as const;
const reviewTypes = ["annual", "mid_year", "probation", "promotion", "corrective"];

export function EmployeePerformance({ employeeId }: { employeeId: number }) {
  const [reviews, setReviews] = useState<Review[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState<Review | null | undefined>();
  const [revision, setRevision] = useState(0);
  const [notice, setNotice] = useState("");
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    apiRequest<{ items: Review[]; total: number }>(`/api/employees/${employeeId}/performance?page=${page}`, { signal: controller.signal })
      .then(result => { setReviews(result.items); setTotal(result.total); })
      .catch((reason) => { if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : "Reviews could not be loaded."); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [employeeId, revision, page]);

  return <section className="contact-section performance-section" aria-label="Performance reviews">
    <div className="performance-heading"><h3>Performance reviews</h3>
      <button className="button button-secondary" onClick={() => { setEditing(null); setNotice(""); }}>Add review</button>
    </div>
    <p>Reviewed evidence for human HR decisions. Saving a score does not approve a promotion.</p>
    {notice && <p role="status">{notice}</p>}
    {loading && <p role="status">Loading performance reviews…</p>}
    {error && <div role="alert"><p>{error}</p><button className="button button-secondary" onClick={() => { setError(""); setLoading(true); setRevision(value => value + 1); }}>Retry reviews</button></div>}
    {!loading && !error && !reviews.length && <p>No performance reviews recorded yet.</p>}
    {!loading && !error && reviews.length > 0 && <>
      {page === 1 && <p className="performance-latest">Latest score: <strong>{reviews[0].score}/{reviews[0].max_score} ({reviews[0].percentage}%)</strong> · {reviews[0].band}</p>}
      <div className="table-scroll"><table className="performance-table"><caption>Review history, most recent first</caption>
        <thead><tr><th>Date</th><th>Period / type</th><th>Score</th><th>Actions</th></tr></thead>
        <tbody>{reviews.map(review => <tr key={review.id}>
          <td>{review.evaluation_date.slice(0, 10)}</td><td>{review.review_period || "Not recorded"}<br />{review.review_type.replaceAll("_", " ")}</td>
          <td>{review.score}/{review.max_score}<br />{review.percentage}% · {review.band}</td>
          <td><button className="button button-secondary" aria-label={`Edit ${review.review_period || "historical"} ${review.review_type.replaceAll("_", " ")} review`} onClick={() => { setEditing(review); setNotice(""); }}>Edit review</button>
            <details><summary>Review evidence</summary>
              <dl>{dimensions.map(([key, label, weight]) => <div key={key}><dt>{label} ({weight}%)</dt><dd>{review[key] ?? "Not recorded"}</dd></div>)}</dl>
              <p>{review.notes || "No notes recorded."}</p>
            </details></td>
        </tr>)}</tbody>
      </table></div>
    </>}
    {!loading && !error && total > 25 && <nav aria-label="Performance history pages" className="header-actions">
      <button className="button button-secondary" disabled={page === 1} onClick={() => { setLoading(true); setEditing(undefined); setPage(value => value - 1); }}>Previous reviews</button>
      <span>Page {page} of {Math.ceil(total / 25)}</span>
      <button className="button button-secondary" disabled={page * 25 >= total} onClick={() => { setLoading(true); setEditing(undefined); setPage(value => value + 1); }}>Next reviews</button>
    </nav>}
    {editing !== undefined && <ReviewForm key={editing?.id ?? "new"} employeeId={employeeId} review={editing}
      onCancel={() => setEditing(undefined)} onSaved={() => { setEditing(undefined); setNotice("Performance review saved."); setLoading(true); setError(""); setPage(1); setRevision(value => value + 1); }} />}
  </section>;
}

function ReviewForm({ employeeId, review, onCancel, onSaved }: {
  employeeId: number; review: Review | null; onCancel: () => void; onSaved: () => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [weighted, setWeighted] = useState(Boolean(review && dimensions.every(([key]) => review[key] !== null)));
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = new FormData(event.currentTarget);
    const payload = {
      score: weighted ? 0 : Number(form.get("score")), max_score: Number(form.get("max_score")),
      evaluation_date: String(form.get("evaluation_date")), review_period: String(form.get("review_period")),
      review_type: String(form.get("review_type")), notes: String(form.get("notes")),
      ...Object.fromEntries(dimensions.map(([key]) => [key, weighted ? Number(form.get(key)) : null])),
    };
    setBusy(true); setError("");
    try {
      await apiRequest(`/api/employees/${employeeId}/performance${review ? `/${review.id}` : ""}`, {
        method: review ? "PUT" : "POST", body: JSON.stringify(payload),
      });
      onSaved();
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Review could not be saved."); }
    finally { setBusy(false); }
  }
  return <form className="performance-form" aria-label={review ? "Edit performance review" : "Add performance review"} onSubmit={submit}>
    <h4>{review ? "Edit performance review" : "Add performance review"}</h4>
    {error && <p role="alert">{error}</p>}
    <fieldset disabled={busy}><legend>Review details</legend>
      <label>Evaluation date<input name="evaluation_date" type="date" required defaultValue={review?.evaluation_date.slice(0, 10) ?? new Date().toISOString().slice(0, 10)} /></label>
      <label>Review period<input name="review_period" required maxLength={100} defaultValue={review?.review_period ?? String(new Date().getFullYear())} /></label>
      <label>Review type<select name="review_type" defaultValue={review?.review_type ?? "annual"}>
        {review && !reviewTypes.includes(review.review_type) && <option value={review.review_type}>{review.review_type} (legacy; choose a current type)</option>}
        {reviewTypes.map(value => <option key={value} value={value}>{value.replaceAll("_", " ")}</option>)}
      </select></label>
      <label>Maximum score<input name="max_score" type="number" min="0.01" max="1000000" step="any" required defaultValue={review?.max_score ?? 100} /></label>
      <label><input type="checkbox" checked={weighted} onChange={event => setWeighted(event.target.checked)} />Use weighted rubric</label>
      {weighted ? dimensions.map(([key, label, weight]) => <label key={key}>{label} ({weight}%)<input name={key} type="number" min="0" step="any" required defaultValue={review?.[key] ?? ""} /></label>) :
        <label>Overall score<input name="score" type="number" min="0" step="any" required defaultValue={review?.score ?? ""} /></label>}
      <label>Review notes<textarea name="notes" maxLength={10000} defaultValue={review?.notes ?? ""} /></label>
      <div className="header-actions"><button className="button button-primary" type="submit">{busy ? "Saving…" : "Save review"}</button><button className="button button-secondary" type="button" onClick={onCancel}>Cancel review</button></div>
    </fieldset>
  </form>;
}
