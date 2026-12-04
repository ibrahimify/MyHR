"use client";

import { FormEvent, useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";
import { useLanguage } from "@/components/language-provider";

type Review = {
  id: number; score: number; max_score: number; percentage: number; band: string;
  evaluation_date: string; review_type: string; review_period: string | null;
  goal_score: number | null; competency_score: number | null;
  conduct_score: number | null; teamwork_score: number | null; notes: string | null;
};
type TrendReview = Pick<Review, "id" | "percentage" | "evaluation_date" | "review_type" | "review_period">;
const dimensions = [
  ["goal_score", "Goals", 40], ["competency_score", "Competency", 30],
  ["conduct_score", "Conduct", 20], ["teamwork_score", "Teamwork", 10],
] as const;
const reviewTypes = ["annual", "mid_year", "probation", "promotion", "corrective"];

export function EmployeePerformance({ employeeId }: { employeeId: number }) {
  const { t } = useLanguage();
  const [reviews, setReviews] = useState<Review[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState<Review | null | undefined>();
  const [revision, setRevision] = useState(0);
  const [notice, setNotice] = useState("");
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [saving, setSaving] = useState(false);
  const trendKey = `${employeeId}:${revision}`;
  const [trendState, setTrendState] = useState<{ key: string; items: TrendReview[]; error: string } | null>(null);
  const currentTrend = trendState?.key === trendKey ? trendState : null;
  useEffect(() => {
    const controller = new AbortController();
    void apiRequest<TrendReview[]>(`/api/employees/${employeeId}/performance/trend`, { signal: controller.signal })
      .then(items => { if (!controller.signal.aborted) setTrendState({ key: trendKey, items, error: "" }); })
      .catch(reason => { if (!controller.signal.aborted) setTrendState({ key: trendKey, items: [], error: reason instanceof Error ? reason.message : "Reviews could not be loaded." }); });
    return () => controller.abort();
  }, [employeeId, trendKey]);
  useEffect(() => {
    const controller = new AbortController();
    apiRequest<{ items: Review[]; total: number }>(`/api/employees/${employeeId}/performance?page=${page}`, { signal: controller.signal })
      .then(result => { setReviews(result.items); setTotal(result.total); })
      .catch((reason) => { if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : "Reviews could not be loaded."); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [employeeId, revision, page]);

  return <section className="contact-section performance-section" aria-label={t("Performance reviews")}>
    <div className="performance-heading"><h3>{t("Performance reviews")}</h3>
      <button className="button button-secondary" disabled={saving} onClick={() => { setEditing(null); setNotice(""); }}>{t("Add review")}</button>
    </div>
    <p>{t("Reviewed evidence for human HR decisions. Saving a score does not approve a promotion.")}</p>
    {notice && <p role="status">{t(notice)}</p>}
    {loading && <p role="status">{t("Loading performance reviews\u2026")}</p>}
    {error && <div role="alert"><p>{t(error)}</p><button className="button button-secondary" onClick={() => { setError(""); setLoading(true); setRevision(value => value + 1); }}>{t("Retry reviews")}</button></div>}
    {!loading && !error && !reviews.length && <p>{t("No performance reviews recorded yet.")}</p>}
    {!loading && !error && reviews.length > 0 && <>
      {page === 1 && <p className="performance-latest">{t("Latest score:")} <strong>{reviews[0].score}/{reviews[0].max_score} ({reviews[0].percentage}%)</strong> · {t(reviews[0].band)}</p>}
      <PerformanceVisuals reviews={reviews} latest={page === 1} trend={currentTrend?.items ?? []} trendLoading={!currentTrend} trendError={currentTrend?.error ?? ""} />
      <div className="table-scroll"><table className="performance-table"><caption>{t("Review history, most recent first")}</caption>
        <thead><tr><th>{t("Date")}</th><th>{t("Period / type")}</th><th>{t("Score")}</th><th>{t("Actions")}</th></tr></thead>
        <tbody>{reviews.map(review => <tr key={review.id}>
          <td>{review.evaluation_date.slice(0, 10)}</td><td>{review.review_period || t("Not recorded")}<br />{t(review.review_type.replaceAll("_", " "))}</td>
          <td>{review.score}/{review.max_score}<br />{review.percentage}% · {t(review.band)}</td>
          <td><button className="button button-secondary" disabled={saving} aria-label={t("Edit {period} {type} review", { period: review.review_period || t("historical"), type: t(review.review_type.replaceAll("_", " ")) })} onClick={() => { setEditing(review); setNotice(""); }}>{t("Edit review")}</button>
            <details><summary>{t("Review evidence")}</summary>
              <dl>{dimensions.map(([key, label, weight]) => <div key={key}><dt>{t(label)} ({weight}%)</dt><dd>{review[key] ?? t("Not recorded")}</dd></div>)}</dl>
              <p>{review.notes || t("No notes recorded.")}</p>
            </details></td>
        </tr>)}</tbody>
      </table></div>
    </>}
    {!loading && !error && total > 25 && <nav aria-label={t("Performance history pages")} className="header-actions">
      <button className="button button-secondary" disabled={saving || page === 1} onClick={() => { setLoading(true); setEditing(undefined); setPage(value => value - 1); }}>{t("Previous reviews")}</button>
      <span>{t("Page {page} of {total}", { page, total: Math.ceil(total / 25) })}</span>
      <button className="button button-secondary" disabled={saving || page * 25 >= total} onClick={() => { setLoading(true); setEditing(undefined); setPage(value => value + 1); }}>{t("Next reviews")}</button>
    </nav>}
    {editing !== undefined && <ReviewForm key={editing?.id ?? "new"} employeeId={employeeId} review={editing} onBusyChange={setSaving}
      onCancel={() => setEditing(undefined)} onSaved={() => { setEditing(undefined); setNotice("Performance review saved."); setLoading(true); setError(""); setPage(1); setRevision(value => value + 1); }} />}
  </section>;
}

function PerformanceVisuals({ reviews, latest, trend, trendLoading, trendError }: {
  reviews: Review[]; latest: boolean; trend: TrendReview[]; trendLoading: boolean; trendError: string;
}) {
  const { t } = useLanguage();
  const review = reviews[0];
  const clamp = (value: number) => Math.min(100, Math.max(0, value));
  const percentage = clamp(review.percentage);
  const circumference = 2 * Math.PI * 42;
  const rubric = dimensions.map(([key]) => review[key]);
  const hasRubric = rubric.every(value => value !== null);
  const rawPercentage = review.max_score > 0 ? review.score / review.max_score * 100 : 0;
  const bandColor = rawPercentage >= 80 ? "var(--success)" : rawPercentage >= 70 ? "var(--brand)" : rawPercentage >= 60 ? "var(--warning)" : "var(--danger)";
  const axes = ["Goals", "Competency", "Conduct", "Teamwork", "Weighted total"];
  const axisPoint = (index: number, radius: number) => {
    const angle = (-90 + index * 72) * Math.PI / 180;
    return { x: 150 + Math.cos(angle) * radius, y: 120 + Math.sin(angle) * radius };
  };
  const radarValues = [...rubric.map(value => value === null ? percentage : clamp(value / (review.max_score || 100) * 100)), percentage];
  const polygonPoints = (values: number[]) => values.map((value, index) => {
    const point = axisPoint(index, value * .65);
    return `${point.x},${point.y}`;
  }).join(" ");
  const ordered = trend;
  const periodLabel = (item: TrendReview) => {
    const period = item.review_period?.trim() ?? "";
    return item.review_type === "annual" && /^\d{4}$/.test(period)
      ? t("FY {year}", { year: period }) : period || item.evaluation_date.slice(0, 7);
  };
  const x = (index: number) => ordered.length === 1 ? 150 : 28 + index / (ordered.length - 1) * 244;
  const y = (value: number) => 112 - (Math.max(50, clamp(value)) - 50) * 1.8;
  return <div className="performance-visuals">
    {latest && <figure><figcaption>{t("Latest score")}</figcaption>
      <svg viewBox="0 0 120 120" role="img" aria-label={t("Latest reviewed performance: {percentage} percent, {band}", { percentage: review.percentage, band: t(review.band) })}>
        <circle cx="60" cy="60" r="42" fill="none" stroke="var(--border)" strokeWidth="9" />
        <circle className="performance-gauge-value" cx="60" cy="60" r="42" fill="none" stroke={bandColor} strokeWidth="9" strokeDasharray={`${circumference * percentage / 100} ${circumference}`} transform="rotate(-90 60 60)" />
        <text x="60" y="60" textAnchor="middle" fill="var(--text)" fontSize="15" fontWeight="650">{review.score}/{review.max_score}</text>
        <text x="60" y="76" textAnchor="middle" fill="var(--text-muted)" fontSize="10">{review.percentage}%</text>
      </svg><p>{t(review.band)}</p>
    </figure>}
    {latest && <figure><figcaption>{t("Rubric profile")}</figcaption>
      <svg viewBox="0 0 300 240" role="img" aria-label={t("Five-axis rubric profile including weighted total; exact recorded values are in Review evidence")}>
        {[0.25, 0.5, 0.75, 1].map(scale => <polygon key={scale} points={polygonPoints(Array(5).fill(scale * 100))} fill="none" stroke="var(--border)" />)}
        {axes.map((label, index) => { const end = axisPoint(index, 65); const labelPoint = axisPoint(index, 96); return <g key={label} data-radar-axis={index}>
          <line x1="150" y1="120" x2={end.x} y2={end.y} stroke="var(--border)" />
          <text x={labelPoint.x} y={labelPoint.y} textAnchor="middle" fill="var(--text-muted)" fontSize="10">{t(label)}<tspan x={labelPoint.x} dy="13">{index < 4 ? `${dimensions[index][2]}%` : t("weighted")}</tspan></text>
        </g>; })}
        <polygon className="performance-radar-values" points={polygonPoints(radarValues)} fill={bandColor} fillOpacity="0.16" stroke={bandColor} strokeWidth="2" />
      </svg>
      {!hasRubric && <p>{t("Missing dimensions use the overall percentage.")}</p>}
    </figure>}
    <figure className="performance-trend"><figcaption>{t("Performance trend")}</figcaption>
      <p>{t("All recorded review periods, in chronological order. Scores are normalized to 100%.")}</p>
      <p>{t("Trend scale 50–100%; values below 50% are shown at the lower edge. Exact values remain in history.")}</p>
      {trendLoading ? <p role="status">{t("Loading performance reviews\u2026")}</p> : trendError ? <p role="alert">{t(trendError)}</p> : !ordered.length ? <p>{t("No review periods recorded yet.")}</p> : <svg viewBox="0 0 300 145" role="img" aria-label={t("Performance trend across {count} reviews, from {start} to {end}; exact dates and scores are in the history table", { count: ordered.length, start: ordered[0].evaluation_date.slice(0,10), end: ordered.at(-1)!.evaluation_date.slice(0,10) })}>
        {[60,70,80,90,100].map(value => <g key={value}><line x1="28" x2="272" y1={y(value)} y2={y(value)} stroke="var(--border)" /><text x="2" y={y(value)+4} fill="var(--text-muted)" fontSize="9">{value}</text></g>)}
        <polyline points={ordered.map((item,index) => `${x(index)},${y(item.percentage)}`).join(" ")} fill="none" stroke="var(--brand)" strokeWidth="2" />
        {ordered.map((item,index) => <circle key={item.id} cx={x(index)} cy={y(item.percentage)} r="3" fill="var(--brand)"><title>{periodLabel(item)} · {item.evaluation_date.slice(0,10)}: {item.percentage}%</title></circle>)}
        <g fill="var(--text-muted)" fontSize="9"><text x="28" y="135">{periodLabel(ordered[0])}</text><text x="272" y="135" textAnchor="end">{periodLabel(ordered.at(-1)!)}</text></g>
      </svg>}
    </figure>
  </div>;
}

function ReviewForm({ employeeId, review, onCancel, onSaved, onBusyChange }: {
  employeeId: number; review: Review | null; onCancel: () => void; onSaved: () => void; onBusyChange: (busy: boolean) => void;
}) {
  const { t } = useLanguage();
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
    setBusy(true); onBusyChange(true); setError("");
    try {
      await apiRequest(`/api/employees/${employeeId}/performance${review ? `/${review.id}` : ""}`, {
        method: review ? "PUT" : "POST", body: JSON.stringify(payload),
      });
      onSaved();
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Review could not be saved."); }
    finally { setBusy(false); onBusyChange(false); }
  }
  return <form className="performance-form" aria-label={t(review ? "Edit performance review" : "Add performance review")} onSubmit={submit}>
    <h4>{t(review ? "Edit performance review" : "Add performance review")}</h4>
    {error && <p role="alert">{t(error)}</p>}
    <fieldset disabled={busy}><legend>{t("Review details")}</legend>
      <label>{t("Evaluation date")}<input name="evaluation_date" type="date" required defaultValue={review?.evaluation_date.slice(0, 10) ?? new Date().toISOString().slice(0, 10)} /></label>
      <label>{t("Review period")}<input name="review_period" required maxLength={100} defaultValue={review?.review_period ?? String(new Date().getFullYear())} /></label>
      <label>{t("Review type")}<select name="review_type" defaultValue={review?.review_type ?? "annual"}>
        {review && !reviewTypes.includes(review.review_type) && <option value={review.review_type}>{t("{type} (legacy; choose a current type)", { type: review.review_type })}</option>}
        {reviewTypes.map(value => <option key={value} value={value}>{t(value.replaceAll("_", " "))}</option>)}
      </select></label>
      <label>{t("Maximum score")}<input name="max_score" type="number" min="0.01" max="1000000" step="any" required defaultValue={review?.max_score ?? 100} /></label>
      <label><input type="checkbox" checked={weighted} onChange={event => setWeighted(event.target.checked)} />{t("Use weighted rubric")}</label>
      {weighted ? dimensions.map(([key, label, weight]) => <label key={key}>{t(label)} ({weight}%)<input name={key} type="number" min="0" step="any" required defaultValue={review?.[key] ?? ""} /></label>) :
        <label>{t("Overall score")}<input name="score" type="number" min="0" step="any" required defaultValue={review?.score ?? ""} /></label>}
      <label>{t("Review notes")}<textarea name="notes" maxLength={10000} defaultValue={review?.notes ?? ""} /></label>
      <div className="header-actions"><button className="button button-primary" type="submit">{t(busy ? "Saving\u2026" : "Save review")}</button><button className="button button-secondary" type="button" onClick={onCancel}>{t("Cancel review")}</button></div>
    </fieldset>
  </form>;
}
