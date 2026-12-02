"use client";

import { useLanguage } from "@/components/language-provider";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Banknote,
  BriefcaseBusiness,
  ChevronRight,
  CircleCheck,
  GraduationCap,
  Pencil,
  Plus,
  RefreshCw,
  ShieldCheck,
  Trash2,
  UsersRound,
} from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { TitleForm } from "@/components/title-form";
import { ApiError } from "@/lib/api";
import { deleteTitle, JobTitle, listTitles } from "@/lib/titles";
import { useModalFocus } from "@/lib/use-modal-focus";

export function TitlesPanel({ standalone = false }: { standalone?: boolean }) {
  const { t, language } = useLanguage();
  const number = (value: number) => value.toLocaleString(language);
  const { user } = useAuth();
  const [titles, setTitles] = useState<JobTitle[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [notice, setNotice] = useState<{ message: string; label: string } | null>(null);
  const [formTitle, setFormTitle] = useState<JobTitle | null | undefined>(undefined);
  const [deleteTarget, setDeleteTarget] = useState<JobTitle | null>(null);
  const [deleting, setDeleting] = useState(false);
  const loadRequest = useRef(0);

  const loadTitles = useCallback((signal?: AbortSignal) => {
    const request = ++loadRequest.current;
    setLoading(true);
    setError("");
    return listTitles(signal)
      .then((rows) => {
        if (request !== loadRequest.current || signal?.aborted) return;
        setTitles(rows);
        setSelectedId((current) => rows.some((row) => row.id === current) ? current : rows[0]?.id ?? null);
      })
      .catch((reason) => {
        if (request !== loadRequest.current || signal?.aborted) return;
        if (reason instanceof DOMException && reason.name === "AbortError") return;
        setError(reason instanceof Error ? reason.message : "Job titles could not be loaded.");
      })
      .finally(() => {
        if (request === loadRequest.current && !signal?.aborted) setLoading(false);
      });
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => void loadTitles(controller.signal), 0);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [loadTitles]);
  useEffect(() => {
    if (!notice) return;
    const timer = window.setTimeout(() => setNotice(null), 4500);
    return () => window.clearTimeout(timer);
  }, [notice]);

  const filtered = useMemo(() => {
    const term = query.trim().toLocaleLowerCase();
    return term ? titles.filter((title) => `${title.name} ${title.label}`.toLocaleLowerCase().includes(term)) : titles;
  }, [query, titles]);
  const selected = titles.find((title) => title.id === selectedId) ?? null;
  const employeeCount = titles.reduce((total, title) => total + title.employee_count, 0);
  const protectedCount = titles.filter((title) => !title.can_delete).length;

  async function confirmDelete() {
    if (!deleteTarget) return;
    setDeleting(true);
    setActionError("");
    try {
      await deleteTitle(deleteTarget.id);
      setDeleteTarget(null);
      setNotice({ message: "{label} was deleted.", label: deleteTarget.label });
      await loadTitles();
    } catch (reason) {
      setActionError(reason instanceof ApiError ? reason.message : "The title could not be deleted.");
      setDeleteTarget(null);
    } finally {
      setDeleting(false);
    }
  }

  return (
    <>
      <header className="page-header">
        <div>
          {standalone && <p className="breadcrumb">{t("System")} <ChevronRight size={13} /> {t("Salary ranges")}</p>}
          <h1>{t("Job titles")}</h1>
          <p>{t("Maintain eligibility requirements, salary bands, and progression defaults.")}</p>
        </div>
        <div className="header-actions">
          <div className="environment-badge" title={t("Your organization is resolved from the signed-in account")}><ShieldCheck size={16} />{t(user ? "Secure workspace" : "Local development")}</div>
          <button className="button button-primary" onClick={() => setFormTitle(null)} type="button"><Plus size={17} />{t("Add title")}</button>
        </div>
      </header>

      <section className="hierarchy-summary" aria-label={t("Title summary")}>
        <div><BriefcaseBusiness size={18} /><span><b>{number(titles.length)}</b><small>{t("Configured titles")}</small></span></div>
        <div><UsersRound size={18} /><span><b>{number(employeeCount)}</b><small>{t("Employee assignments")}</small></span></div>
        <div><ShieldCheck size={18} /><span><b>{number(protectedCount)}</b><small>{t("Protected by dependencies")}</small></span></div>
      </section>

      <section className="directory-panel title-panel" aria-label={t("Job title directory")}>
        <div className="panel-heading">
          <div><span className="panel-icon"><BriefcaseBusiness size={18} /></span><div><h2>{t("Title directory")}</h2><p>{t("Select a title to inspect its policy and compensation settings.")}</p></div></div>
          <button className="icon-button" onClick={() => void loadTitles()} aria-label={t("Refresh titles")} title={t("Refresh titles")} type="button"><RefreshCw size={17} /></button>
        </div>
        {actionError && <div className="action-error" role="alert"><span>{t(actionError)}</span><button className="icon-button" onClick={() => setActionError("")} aria-label={t("Dismiss error")} type="button">&times;</button></div>}
        <div className="title-search"><label className="search-control"><BriefcaseBusiness size={16} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder={t("Search by code or name")} aria-label={t("Search titles")} />{query && <button onClick={() => setQuery("")} type="button">{t("Clear")}</button>}</label><span className="record-count">{t("{count} shown", { count: number(filtered.length) })}</span></div>
        <div className="title-layout">
          <section className="title-list-region" aria-busy={loading} aria-label={t("Configured job titles")}>
            {loading && <div className="hierarchy-loading"><span /><span /><span /></div>}
            {!loading && error && <div className="state-message error"><h3>{t("Titles unavailable")}</h3><p>{t(error)}</p><button className="button button-secondary" onClick={() => void loadTitles()} type="button">{t("Try again")}</button></div>}
            {!loading && !error && filtered.length === 0 && <div className="state-message"><h3>{t(titles.length ? "No matching titles" : "No titles yet")}</h3><p>{t(titles.length ? "Change the search to see other titles." : "Add the first job title to define the role framework.")}</p></div>}
            {!loading && !error && filtered.map((title) => <button className={`title-row ${selectedId === title.id ? "selected" : ""}`} onClick={() => setSelectedId(title.id)} key={title.id} type="button"><span className="title-code">{title.name}</span><span className="title-row-copy"><b>{title.label}</b><small>{formatMoney(title.base_salary_min, title.currency, language)} - {formatMoney(title.base_salary_max, title.currency, language)}</small></span><span className="tree-count">{number(title.employee_count)}</span><ChevronRight size={16} /></button>)}
          </section>
          <section className="title-detail-region" aria-live="polite">
            {!selected && <div className="state-message"><h3>{t("Select a job title")}</h3><p>{t("Choose a title to inspect its requirements and compensation settings.")}</p></div>}
            {selected && <article className="title-detail">
              <header><span className="title-detail-code">{selected.name}</span><div><p>{t("Job title")}</p><h2>{selected.label}</h2><span>{t(selected.employee_count === 1 ? "{count} employee assigned" : "{count} employees assigned", { count: number(selected.employee_count) })}</span></div></header>
              <div className="title-policy-block"><h3><GraduationCap size={16} />{t("Eligibility")}</h3><dl><div><dt>{t("Minimum degree")}</dt><dd>{t(selected.degree_requirement === "any" ? "Any degree" : selected.degree_requirement)}</dd></div><div><dt>{t("Promotion increase")}</dt><dd>{formatPercent(selected.promotion_salary_increase_pct, language)}</dd></div></dl></div>
              <div className="title-policy-block"><h3><Banknote size={16} />{t("Compensation")}</h3><dl><div><dt>{t("Salary band")}</dt><dd>{formatMoney(selected.base_salary_min, selected.currency, language)} - {formatMoney(selected.base_salary_max, selected.currency, language)}</dd></div><div><dt>{t("Annual increment")}</dt><dd>{selected.annual_increment_type === "percentage" ? formatPercent(selected.annual_increment_value, language) : formatMoney(selected.annual_increment_value, selected.currency, language)}</dd></div></dl></div>
              <div className="title-policy-block"><h3>{t("Promotion track")}</h3>{selected.promotion_tracks?.length ? selected.promotion_tracks.map(track => <div key={track.id}><p>{titles.find(item => item.id === track.target_title_id)?.label ?? t("Unavailable title")}</p><p>{t("{count} months", { count: track.base_months })} / {formatPercent(track.target_salary_increase_pct, language)} / {t(track.is_active ? "Active" : "Inactive")}</p></div>) : <p>{t("No promotion target")}</p>}</div>
              <div className="title-dependencies"><h3>{t("Dependencies")}</h3><span>{t("{count} employees", { count: number(selected.employee_count) })}</span><span>{t("{count} progression rules", { count: number(selected.incoming_rule_count + selected.outgoing_rule_count) })}</span><span>{t("{count} history records", { count: number(selected.promotion_history_count) })}</span></div>
              <div className="unit-actions"><button className="button button-secondary" onClick={() => setFormTitle(selected)} type="button"><Pencil size={16} />{t("Edit")}</button><button className="button button-danger" onClick={() => setDeleteTarget(selected)} disabled={!selected.can_delete} title={t(selected.can_delete ? "Delete title" : "This title has active dependencies")} type="button"><Trash2 size={16} />{t("Delete")}</button></div>
              {!selected.can_delete && <p className="unit-guardrail">{t("Reassign employees and remove progression dependencies before deleting this title.")}</p>}
            </article>}
          </section>
        </div>
      </section>

      {formTitle !== undefined && <TitleForm title={formTitle ?? undefined} titles={titles} onClose={() => setFormTitle(undefined)} onSaved={(saved, created) => { setFormTitle(undefined); setNotice({ message: created ? "{label} was added." : "{label} was updated.", label: saved.label }); void loadTitles().then(() => setSelectedId(saved.id)); }} />}
      {deleteTarget && <DeleteTitleDialog title={deleteTarget} deleting={deleting} onCancel={() => setDeleteTarget(null)} onConfirm={() => void confirmDelete()} />}
      {notice && <div className="toast" role="status"><CircleCheck size={18} />{t(notice.message, { label: notice.label })}</div>}
    </>
  );
}

function DeleteTitleDialog({ title, deleting, onCancel, onConfirm }: { title: JobTitle; deleting: boolean; onCancel: () => void; onConfirm: () => void }) {
  const { t } = useLanguage();
  const dialogRef = useRef<HTMLElement>(null);
  const cancelRef = useRef<HTMLButtonElement>(null);
  useModalFocus(dialogRef, cancelRef, onCancel, deleting);
  return <div className="dialog-backdrop confirm-backdrop" onMouseDown={(event) => event.target === event.currentTarget && !deleting && onCancel()}><section ref={dialogRef} className="confirm-dialog" role="alertdialog" aria-modal="true" aria-labelledby="delete-title-heading"><span className="confirm-icon"><Trash2 size={20} /></span><h2 id="delete-title-heading">{t("Delete {label}?", { label: title.label })}</h2><p>{t("This permanently removes the title from the role framework.")}</p><div><button ref={cancelRef} className="button button-secondary" onClick={onCancel} disabled={deleting} type="button">{t("Cancel")}</button><button className="button button-danger" onClick={onConfirm} disabled={deleting} type="button">{t(deleting ? "Deleting..." : "Delete title")}</button></div></section></div>;
}

function formatMoney(value: number, currency: string, language: string) {
  try { return new Intl.NumberFormat(language, { style: "currency", currency, maximumFractionDigits: 0 }).format(value); }
  catch { return `${value.toLocaleString(language)} ${currency}`; }
}

function formatPercent(value: number, language: string) {
  return `${value.toLocaleString(language, { maximumFractionDigits: 2 })}%`;
}
