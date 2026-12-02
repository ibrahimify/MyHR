"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { useLanguage } from "@/components/language-provider";
import { apiRequest } from "@/lib/api";
import { useModalFocus } from "@/lib/use-modal-focus";

export type Rule = { id: number; from_title: string; to_title: string; base_months: number; salary_increase_pct: number; is_active: boolean };

export function PromotionRulesPanel() {
  const { t } = useLanguage();
  const [rules, setRules] = useState<Rule[]>([]);
  const [rule, setRule] = useState<Rule | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const load = useCallback(async (signal?: AbortSignal) => {
    setLoading(true); setError("");
    try {
      const data = await apiRequest<{ rules: Rule[] }>("/api/progression", { signal });
      if (!signal?.aborted) setRules(data.rules);
    } catch (reason) {
      if (!signal?.aborted) setError(reason instanceof Error ? reason.message : "Promotion rules could not be loaded.");
    } finally { if (!signal?.aborted) setLoading(false); }
  }, []);
  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => void load(controller.signal), 0);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [load]);
  return <section className="recognition-history"><h2>{t("Promotion rules")}</h2>
    {notice && <p role="status">{t(notice)}</p>}
    {error && <div role="alert">{t(error)} <button className="button button-secondary" onClick={() => void load()}>{t("Retry")}</button></div>}
    {loading ? <p role="status">{t("Loading promotion rules...")}</p> : rules.length === 0 && !error ? <p className="empty-state">{t("No promotion rules configured.")}</p> :
      <div className="recognition-records">{rules.map(row => <article className="recognition-record" key={row.id}><h3>{t("{from} to {to}", { from: row.from_title, to: row.to_title })}</h3><p>{t("{months} months · {increase}% salary increase", { months: row.base_months, increase: row.salary_increase_pct })}</p><p>{t(row.is_active ? "Active" : "Inactive")}</p><button className="button button-secondary" onClick={() => setRule(row)}>{t("Edit rule")}</button></article>)}</div>}
    {rule && <RuleDialog rule={rule} onClose={() => setRule(null)} onSaved={() => { setRule(null); setNotice("Promotion rule updated."); void load(); }} />}
  </section>;
}

export function RuleDialog({ rule, onClose, onSaved }: { rule: Rule; onClose: () => void; onSaved: () => void }) {
  const { t } = useLanguage();
  const [saving, setSaving] = useState(false); const [error, setError] = useState(""); const dialog = useRef<HTMLElement>(null); const first = useRef<HTMLInputElement>(null);
  useModalFocus(dialog, first, onClose, saving);
  async function submit(event: FormEvent<HTMLFormElement>) { event.preventDefault(); if (saving) return; const data = new FormData(event.currentTarget); setSaving(true); setError(""); try { await apiRequest(`/api/progression/rules/${rule.id}`, { method: "PATCH", body: JSON.stringify({ base_months: Number(data.get("months")), salary_increase_pct: Number(data.get("salary")) }) }); onSaved(); } catch (reason) { setError(reason instanceof Error ? reason.message : "Rule update failed."); } finally { setSaving(false); } }
  return <div className="dialog-backdrop"><section className="form-dialog recognition-dialog" ref={dialog} role="dialog" aria-modal="true" aria-labelledby="rule-heading"><header className="form-dialog-header"><h2 id="rule-heading">{t("Edit promotion rule")}</h2></header><form onSubmit={(event) => void submit(event)}><div className="form-dialog-body recognition-form"><p>{t("{from} to {to}", { from: rule.from_title, to: rule.to_title })}</p><label>{t("Base duration in months")}<input ref={first} name="months" type="number" min={1} max={120} defaultValue={rule.base_months} required disabled={saving} /></label><label>{t("Promotion salary increase (%)")}<input name="salary" type="number" min={0} max={100} step="0.1" defaultValue={rule.salary_increase_pct} required disabled={saving} /></label><p>{t("The increase belongs to the target title and applies to every transition into it, matching desktop policy.")}</p>{error && <p role="alert">{t(error)}</p>}</div><footer className="form-actions"><button className="button button-secondary" type="button" disabled={saving} onClick={onClose}>{t("Cancel")}</button><button className="button button-primary" type="submit" disabled={saving}>{t(saving ? "Saving..." : "Save rule")}</button></footer></form></section></div>;
}
