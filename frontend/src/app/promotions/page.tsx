"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { RefreshCw, TrendingUp, X } from "lucide-react";
import { Rule, RuleDialog } from "@/components/promotion-rules-panel";
import { AppShell } from "@/components/app-shell";
import { RequireAuth } from "@/components/auth-provider";
import { apiRequest } from "@/lib/api";
import { useModalFocus } from "@/lib/use-modal-focus";
import { useLanguage } from "@/components/language-provider";

type Kind = "promotion" | "increment";
type Quote = { employee_id: number; employee_ref: string; name: string; current_title: string; next_title?: string; salary_before: number; salary_after: number; currency: string; eligible: boolean; revision: string; kind: Kind; race?: { months_remaining: number; months_elapsed: number; commendation_reduction: number; sanction_addition: number }; evidence?: { recommendation_label: string; latest_score: string; performance_band: string; warnings: string[]; strengths: string[] } };
type History = { id: number; kind: Kind; name: string; occurred_at: string; detail: string; notes: string };
type Workspace = { promotions: Quote[]; increments: Quote[]; rules: Rule[]; history: History[] };

export default function PromotionsPage() { return <RequireAuth><ProgressionWorkspace /></RequireAuth>; }

function ProgressionWorkspace() {
  const { t } = useLanguage();
  const [data, setData] = useState<Workspace>({ promotions: [], increments: [], rules: [], history: [] });
  const [tab, setTab] = useState("promotions");
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState<{ message: string; parameters?: Record<string, string | number> } | null>(null);
  const [review, setReview] = useState<Quote | null>(null);
  const [bulk, setBulk] = useState(false);
  const [rule, setRule] = useState<Rule | null>(null);
  const [reviewing, setReviewing] = useState(false);
  const sequence = useRef(0);
  const reviewSequence = useRef(0);
  const load = useCallback(async () => {
    const request = ++sequence.current;
    setLoading(true); setError("");
    try { const result = await apiRequest<Workspace>("/api/progression"); if (request === sequence.current) setData(result); }
    catch (reason) { if (request === sequence.current) setError(reason instanceof Error ? reason.message : "Progression could not be loaded."); }
    finally { if (request === sequence.current) setLoading(false); }
  }, []);
  useEffect(() => { const timer = window.setTimeout(() => void load(), 0); const requests = sequence; const reviews = reviewSequence; return () => { window.clearTimeout(timer); requests.current++; reviews.current++; }; }, [load]);
  async function openReview(row: Quote) {
    const request = ++reviewSequence.current;
    setReviewing(true); setError("");
    try { const quote = await apiRequest<Quote>(`/api/progression/${row.kind}/${row.employee_id}/preview`); if (request === reviewSequence.current) setReview(quote); }
    catch (reason) { if (request === reviewSequence.current) setError(reason instanceof Error ? reason.message : "The review could not be loaded."); }
    finally { if (request === reviewSequence.current) setReviewing(false); }
  }
  const rows = tab === "increments" ? data.increments : data.promotions;
  return <AppShell activePath="/promotions">
    <header className="page-header"><div><p className="breadcrumb">{t("Growth / Promotions")}</p><h1>{t("Promotions & salary progression")}</h1><p>{t("Review eligibility, supporting evidence and salary changes before each manual approval.")}</p></div><button className="button button-secondary" disabled={loading} onClick={() => void load()}><RefreshCw size={16} />{t("Refresh")}</button></header>
    <section className="hierarchy-summary" aria-label={t("Progression summary")}><div><TrendingUp size={18} /><span><b>{data.promotions.filter((row) => row.eligible).length}</b><small>{t("Eligible for promotion")}</small></span></div><div><span><b>{data.increments.length}</b><small>{t("Annual increments due")}</small></span></div><div><span><b>{data.promotions.filter((row) => !row.eligible && (row.race?.months_remaining ?? 99) <= 6).length}</b><small>{t("Eligible within six months")}</small></span></div></section>
    <div className="progression-tabs" role="tablist" aria-label={t("Progression views")}>{["promotions", "increments", "rules", "history"].map((name) => <button key={name} role="tab" aria-selected={tab === name} aria-controls="progression-panel" id={`tab-${name}`} onClick={() => setTab(name)}>{t(name === "increments" ? "Salary increments" : name[0].toUpperCase() + name.slice(1))}</button>)}</div>
    {notice && <p role="status" className="notice">{t(notice.message, notice.parameters)}</p>}{error && <div role="alert" className="error-banner">{t(error)}<button onClick={() => void load()} className="button button-secondary">{t("Retry")}</button></div>}
    <section className="recognition-history" role="tabpanel" id="progression-panel" aria-labelledby={`tab-${tab}`}>
      <div className="recognition-toolbar"><label>{t("Search")}<input aria-label={t("Search progression")} value={query} onChange={(event) => setQuery(event.target.value)} placeholder={t("Employee, title or history")} /></label>{tab === "increments" && <button className="button button-primary" disabled={loading || data.increments.length === 0 || data.increments.length > 200} onClick={() => setBulk(true)}>{t("Review all due increments")}</button>}{reviewing && <span role="status">{t("Loading current review...")}</span>}</div>
      {loading ? <p role="status">{t("Loading progression...")}</p> : tab === "rules" ? <div className="recognition-records">{data.rules.filter((row) => `${row.from_title} ${row.to_title}`.toLowerCase().includes(query.toLowerCase())).map((row) => <article className="recognition-record" key={row.id}><h2>{t("{from} to {to}", { from: row.from_title, to: row.to_title })}</h2><p>{t("{months} months \u00b7 {percent}% salary increase", { months: row.base_months, percent: row.salary_increase_pct })}</p><p>{t(row.is_active ? "Active" : "Inactive")}</p><button className="button button-secondary" onClick={() => setRule(row)}>{t("Edit rule")}</button></article>)}</div> : tab === "history" ? <><p>{t("Latest 100 progression events")}</p><div className="recognition-records">{data.history.filter((row) => `${row.name} ${row.detail}`.toLowerCase().includes(query.toLowerCase())).map((row) => <article className="recognition-record" key={`${row.kind}-${row.id}`}><small>{row.occurred_at.slice(0, 10)} · {t(row.kind)}</small><h2>{row.name}</h2><p>{row.detail}</p><p>{row.notes}</p></article>)}</div></> : <div className="recognition-records">{rows.filter((row) => `${row.name} ${row.employee_ref} ${row.current_title}`.toLowerCase().includes(query.toLowerCase())).map((row) => <article className="recognition-record" key={row.employee_id}><small>{row.employee_ref}</small><h2>{row.name}</h2><p>{row.next_title ? t("{from} to {to}", { from: row.current_title, to: row.next_title }) : t("{title} \u00b7 Annual increment", { title: row.current_title })}</p><p>{money(row.salary_before, row.currency)} → {money(row.salary_after, row.currency)}</p>{row.race && <p>{t("{eligibility} \u00b7 {credit} months credit \u00b7 {delay} months delay", { eligibility: row.eligible ? t("Eligible now") : t("{count} months remaining", { count: row.race.months_remaining }), credit: row.race.commendation_reduction, delay: row.race.sanction_addition })}</p>}<button className="button button-primary" disabled={!row.eligible || reviewing} onClick={() => void openReview(row)}>{t(row.kind === "promotion" ? "Review promotion" : "Review increment")}</button></article>)}{rows.length === 0 && <p className="empty-state">{t(tab === "increments" ? "No annual increments due." : "No configured promotion candidates.")}</p>}</div>}
    </section>
    {review && <ApprovalDialog quote={review} onClose={() => setReview(null)} onSaved={() => { setNotice({ message: review.kind === "promotion" ? "{name}: promotion approved." : "{name}: increment approved.", parameters: { name: review.name } }); setReview(null); void load(); }} />}
    {bulk && <BulkDialog quotes={data.increments} onClose={() => setBulk(false)} onSaved={(approved, failures) => { setBulk(false); setNotice({ message: "{count} annual increments approved.", parameters: { count: approved } }); void load().then(() => { if (failures.length) setError(failures.join(" ")); }); }} />}
    {rule && <RuleDialog rule={rule} onClose={() => setRule(null)} onSaved={() => { setRule(null); setNotice({ message: "Promotion rule updated." }); void load(); }} />}
  </AppShell>;
}

function ApprovalDialog({ quote, onClose, onSaved }: { quote: Quote; onClose: () => void; onSaved: () => void }) {
  const { t } = useLanguage();
  const [saving, setSaving] = useState(false); const [error, setError] = useState(""); const [acknowledged, setAcknowledged] = useState(false);
  const dialog = useRef<HTMLElement>(null); const cancel = useRef<HTMLButtonElement>(null);
  useModalFocus(dialog, cancel, onClose, saving);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (saving || !quote.eligible || !acknowledged) return;
    const notes = String(new FormData(event.currentTarget).get("notes") ?? ""); setSaving(true); setError("");
    try { await apiRequest(`/api/progression/${quote.kind}/${quote.employee_id}/approve`, { method: "POST", body: JSON.stringify({ revision: quote.revision, notes }) }); onSaved(); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Approval failed."); }
    finally { setSaving(false); }
  }
  return <div className="dialog-backdrop"><section className="form-dialog recognition-dialog" ref={dialog} role="dialog" aria-modal="true" aria-labelledby="approval-heading"><header className="form-dialog-header"><h2 id="approval-heading">{t(quote.kind === "promotion" ? "Review promotion" : "Review increment")}</h2><button className="icon-button" onClick={onClose} disabled={saving} aria-label={t("Close")}><X size={18} /></button></header><form onSubmit={(event) => void submit(event)}><div className="form-dialog-body recognition-form"><h3>{quote.name}</h3><p>{quote.next_title ? t("{from} to {to}", { from: quote.current_title, to: quote.next_title }) : t("{title} \u00b7 Annual increment", { title: quote.current_title })}</p><p>{money(quote.salary_before, quote.currency)} → <strong>{money(quote.salary_after, quote.currency)}</strong></p>{quote.evidence && <><h3>{t(quote.evidence.recommendation_label)}</h3><p>{t("Latest performance: {score} \u00b7 {band}", { score: t(quote.evidence.latest_score), band: t(quote.evidence.performance_band) })}</p>{quote.evidence.warnings.map((warning) => <p className="review-warning" key={warning}>{t(warning)}</p>)}{quote.evidence.strengths.map((strength) => <p key={strength}>{t(strength)}</p>)}</>}<p>{t("Eligibility comes from the existing progression policy. Supporting evidence requires your review.")}</p><label>{t("Approval notes")}<textarea name="notes" maxLength={2000} disabled={saving} /></label><label><input type="checkbox" checked={acknowledged} onChange={(event) => setAcknowledged(event.target.checked)} disabled={saving} /> {t("I reviewed the evidence and salary change.")}</label>{!quote.eligible && <p role="alert">{t("This employee is not eligible.")}</p>}{error && <p role="alert">{t(error)} {t("Close this dialog and refresh the review if information changed.")}</p>}</div><footer className="form-actions"><button type="button" ref={cancel} className="button button-secondary" disabled={saving} onClick={onClose}>{t("Cancel")}</button><button className="button button-primary" disabled={saving || !quote.eligible || !acknowledged} type="submit">{t(saving ? "Approving..." : "Approve")}</button></footer></form></section></div>;
}


function money(value: number, currency: string) { return `${currency} ${value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`; }

function BulkDialog({ quotes, onClose, onSaved }: { quotes: Quote[]; onClose: () => void; onSaved: (approved: number, failures: string[]) => void }) {
  const { t } = useLanguage();
  const [saving, setSaving] = useState(false); const [checked, setChecked] = useState(false); const [error, setError] = useState("");
  const dialog = useRef<HTMLElement>(null); const cancel = useRef<HTMLButtonElement>(null);
  useModalFocus(dialog, cancel, onClose, saving);
  async function approveAll() {
    if (saving || !checked) return; setSaving(true); setError("");
    try { const result = await apiRequest<{ items: { employee_id: number; success: boolean; error?: string }[] }>("/api/progression/increments/approve-batch", { method: "POST", body: JSON.stringify({ items: quotes.map((quote) => ({ employee_id: quote.employee_id, revision: quote.revision })) }) }); onSaved(result.items.filter((row) => row.success).length, result.items.filter((row) => !row.success).map((row) => `${quotes.find((quote) => quote.employee_id === row.employee_id)?.name}: ${row.error}`)); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Batch approval failed. Refresh history before retrying; some requests may have committed."); }
    finally { setSaving(false); }
  }
  return <div className="dialog-backdrop"><section className="form-dialog recognition-dialog" ref={dialog} role="dialog" aria-modal="true" aria-labelledby="batch-heading"><div className="form-dialog-body recognition-form"><h2 id="batch-heading">{t("Review all due increments")}</h2><p>{t("Each approval commits separately. Changed or ineligible records will be reported individually.")}</p>{quotes.map((quote) => <p key={quote.employee_id}><strong>{quote.name}</strong><br />{t("{from} to {to}", { from: money(quote.salary_before, quote.currency), to: money(quote.salary_after, quote.currency) })}</p>)}<label><input type="checkbox" checked={checked} disabled={saving} onChange={(event) => setChecked(event.target.checked)} /> {t("I reviewed every listed salary change.")}</label>{error && <p role="alert">{t(error)}</p>}</div><footer className="form-actions"><button ref={cancel} className="button button-secondary" disabled={saving} onClick={onClose}>{t("Cancel")}</button><button className="button button-primary" disabled={saving || !checked} onClick={() => void approveAll()}>{t(saving ? "Approving..." : "Approve listed increments")}</button></footer></section></div>;
}
