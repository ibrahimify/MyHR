"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { useLanguage } from "@/components/language-provider";
import { TitleForm } from "@/components/title-form";
import { apiRequest } from "@/lib/api";
import { deleteTitle, JobTitle, listTitles } from "@/lib/titles";

type Mode = "summary" | "levels" | "salary" | "increments";
export function SettingsPolicyPanel({ mode }: { mode: Mode }) {
  const { t } = useLanguage();
  const [titles, setTitles] = useState<JobTitle[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState<JobTitle | null | undefined>();
  const [deleting, setDeleting] = useState<JobTitle | null>(null);
  const load = useCallback(async (signal?: AbortSignal) => {
    setLoading(true); setError("");
    try { const rows = await listTitles(signal); if (!signal?.aborted) setTitles(rows); }
    catch (reason) { if (!signal?.aborted) setError(reason instanceof Error ? reason.message : "Configuration could not be loaded."); }
    finally { if (!signal?.aborted) setLoading(false); }
  }, []);
  useEffect(() => { const controller = new AbortController(); const timer = window.setTimeout(() => void load(controller.signal), 0); return () => { window.clearTimeout(timer); controller.abort(); }; }, [load]);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (busy) return;
    const data = new FormData(event.currentTarget);
    setBusy(true); setError(""); setMessage("");
    let saved = 0;
    try {
      for (const title of titles) {
        const changes = mode === "salary" ? {
          base_salary_min: Number(data.get(`min-${title.id}`)),
          base_salary_max: Number(data.get(`max-${title.id}`)),
          currency: String(data.get(`currency-${title.id}`)).trim().toUpperCase(),
        } : {
          annual_increment_type: String(data.get(`type-${title.id}`)),
          annual_increment_value: Number(data.get(`value-${title.id}`)),
        };
        if (Object.entries(changes).every(([key, value]) => title[key as keyof JobTitle] === value)) continue;
        const updated = await apiRequest<JobTitle>(`/api/titles/${title.id}`, { method: "PATCH", body: JSON.stringify(changes) });
        setTitles(rows => rows.map(row => row.id === updated.id ? updated : row));
        saved++;
      }
      setMessage("Configuration saved.");
    } catch (reason) {
      setError(`${saved} ${t("level(s) saved before the error.")} ${reason instanceof Error ? reason.message : t("Save failed.")}`);
    } finally { setBusy(false); }
  }
  async function remove() {
    if (!deleting || busy) return;
    setBusy(true); setError("");
    try { await deleteTitle(deleting.id); setTitles(rows => rows.filter(row => row.id !== deleting.id)); setDeleting(null); setMessage("Level deleted."); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Delete failed."); }
    finally { setBusy(false); }
  }
  const tracks = titles.flatMap(title => (title.promotion_tracks ?? []).filter(track => track.is_active).map(track => ({ title, track })));
  return <div className="settings-policy">
    {loading && <p role="status">{t("Loading configuration...")}</p>}
    {error && <p role="alert">{error} <button type="button" className="button button-secondary" disabled={busy} onClick={() => void load()}>{t("Retry")}</button></p>}
    {message && <p role="status">{t(message)}</p>}
    {!loading && mode === "summary" && <>
      <aside className="settings-info"><h2>{t("Configuration Review")}</h2><p>{t("Review the current salary, promotion and annual increment policies.")}</p></aside>
      <div className="settings-summary-metrics">{[["Configured Levels", titles.length], ["Active Promotion Tracks", tracks.length], ["Salary Currency", [...new Set(titles.map(row => row.currency))].join(", ") || "—"], ["Other Employees", titles.filter(row => row.name === "Other").reduce((n, row) => n + row.employee_count, 0)]].map(([label, value]) => <article key={label}><span>{t(String(label))}</span><b>{value}</b></article>)}</div>
      <section className="settings-card"><h2>{t("Salary Policy")}</h2><div className="settings-table-scroll"><table><thead><tr>{["Level", "Name", "Minimum Salary", "Maximum Salary", "Currency"].map(label => <th key={label}>{t(label)}</th>)}</tr></thead><tbody>{titles.map(row => <tr key={row.id}><td>{row.name}</td><td>{row.label}</td><td>{row.base_salary_min}</td><td>{row.base_salary_max}</td><td>{row.currency}</td></tr>)}</tbody></table></div></section>
      <section className="settings-card"><h2>{t("Promotion Policy")}</h2><div className="settings-table-scroll"><table><thead><tr>{["Level", "Target", "Months", "Raise"].map(label => <th key={label}>{t(label)}</th>)}</tr></thead><tbody>{tracks.map(({ title, track }) => <tr key={track.id}><td>{title.name}</td><td>{titles.find(row => row.id === track.target_title_id)?.name ?? "—"}</td><td>{track.base_months}</td><td>{track.target_salary_increase_pct}%</td></tr>)}</tbody></table></div></section>
      <section className="settings-card"><h2>{t("Increment Policy")}</h2><div className="settings-table-scroll"><table><thead><tr>{["Level", "Increment Type", "Increment Value"].map(label => <th key={label}>{t(label)}</th>)}</tr></thead><tbody>{titles.map(row => <tr key={row.id}><td>{row.name}</td><td>{t(row.annual_increment_type === "percentage" ? "Percentage" : "Fixed amount")}</td><td>{row.annual_increment_value}{row.annual_increment_type === "percentage" ? "%" : ` ${row.currency}`}</td></tr>)}</tbody></table></div></section>
    </>}
    {!loading && mode === "levels" && <>
      <div className="settings-section-heading"><h2>{t("Level Management")}</h2><button type="button" className="button button-primary" onClick={() => setEditing(null)}>{t("Add Level")}</button></div>
      <aside className="settings-info"><h3>{t("Level Creation Rules")}</h3><p>{t("Levels define entry qualifications, salary ranges and progression. Levels with employee or history dependencies cannot be deleted.")}</p></aside>
      <div className="settings-card settings-table-scroll"><table><thead><tr>{["Level", "Name", "Degree", "Salary", "Annual", "Target", "Months", "Raise", "Actions"].map(label => <th key={label}>{t(label)}</th>)}</tr></thead><tbody>{titles.map(row => <tr key={row.id}><td>{row.name}</td><td>{row.label}</td><td>{row.degree_requirement}</td><td>{row.base_salary_min}–{row.base_salary_max} {row.currency}</td><td>{row.annual_increment_value}{row.annual_increment_type === "percentage" ? "%" : ` ${row.currency}`}</td><td>{row.promotion_tracks?.map(track => titles.find(item => item.id === track.target_title_id)?.name).join(", ") || "—"}</td><td>{row.promotion_tracks?.map(track => track.base_months).join(", ") || "—"}</td><td>{row.promotion_salary_increase_pct}%</td><td><button type="button" className="button button-secondary" onClick={() => setEditing(row)}>{t("Edit")}</button> <button type="button" className="button button-secondary" disabled={!row.can_delete} onClick={() => setDeleting(row)}>{t("Delete")}</button></td></tr>)}</tbody></table></div>
    </>}
    {!loading && (mode === "salary" || mode === "increments") && <form onSubmit={event => void save(event)}>
      <aside className="settings-info"><h2>{t(mode === "salary" ? "Salary Range Configuration" : "Annual Increment Rules")}</h2><p>{t(mode === "salary" ? "Configure minimum and maximum salaries for each level." : "Annual increments apply after one year of service and are reviewed before approval.")}</p></aside>
      <fieldset disabled={busy} className="settings-policy-grid">{titles.map(row => <section className="settings-card recognition-form" key={row.id}><h3>{row.name} · {row.label}</h3>{mode === "salary" ? <>
        <label>{t("Minimum Salary")}<input name={`min-${row.id}`} type="number" min="0" step="0.01" required defaultValue={row.base_salary_min} /></label>
        <label>{t("Currency")}<input name={`currency-${row.id}`} minLength={3} maxLength={10} required defaultValue={row.currency} /></label>
        <label>{t("Maximum Salary")}<input name={`max-${row.id}`} type="number" min="0.01" step="0.01" required defaultValue={row.base_salary_max} /></label>
      </> : <>
        <label>{t("Increment Type")}<select name={`type-${row.id}`} defaultValue={row.annual_increment_type}><option value="percentage">{t("Percentage")}</option><option value="fixed">{t("Fixed amount")}</option></select></label>
        <label>{t("Increment Value")}<input name={`value-${row.id}`} type="number" min="0" step="0.01" required defaultValue={row.annual_increment_value} /></label>
      </>}</section>)}</fieldset>
      <button className="button button-primary" disabled={busy || !titles.length}>{t(busy ? "Saving..." : mode === "salary" ? "Save Salary Ranges" : "Save Annual Increment Rules")}</button>
    </form>}
    {editing !== undefined && <TitleForm title={editing ?? undefined} titles={titles} onClose={() => setEditing(undefined)} onSaved={() => { setEditing(undefined); void load(); }} />}
    {deleting && <section className="settings-card" role="alert" aria-label={t("Confirm level deletion")}><p>{t("Delete {label}?", { label: deleting.label })}</p><button className="button button-secondary" type="button" disabled={busy} onClick={() => setDeleting(null)}>{t("Cancel")}</button> <button className="button button-danger" type="button" disabled={busy} onClick={() => void remove()}>{t("Delete")}</button></section>}
  </div>;
}
