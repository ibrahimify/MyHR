"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { Award, TriangleAlert, RefreshCw, Plus, X } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { RequireAuth } from "@/components/auth-provider";
import { apiRequest } from "@/lib/api";
import { useModalFocus } from "@/lib/use-modal-focus";

type Kind = "commendations" | "sanctions";
type EmployeeOption = { id: number; name: string; employee_id: string; commendation_count: number };
type RecordItem = {
  id: number; reference: string; title?: string; description?: string; category?: number;
  months_impact?: number; recipients: string[]; issued_at: string;
  reason?: string; sanction_type?: string; delay_months?: number; is_resolved?: boolean;
};

export function RecognitionWorkspace({ kind }: { kind: Kind }) {
  return <RequireAuth><Workspace key={kind} kind={kind} /></RequireAuth>;
}

function Workspace({ kind }: { kind: Kind }) {
  const commendations = kind === "commendations";
  const heading = commendations ? "Commendations" : "Sanctions";
  const [items, setItems] = useState<RecordItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("all");
  const [issuing, setIssuing] = useState(false);
  const [resolving, setResolving] = useState<RecordItem | null>(null);
  const [saving, setSaving] = useState(false);
  const request = useRef(0);
  const load = useCallback(async () => {
    const current = ++request.current;
    setLoading(true); setError("");
    try {
      const result = await apiRequest<{ items: RecordItem[] }>(`/api/${kind}`);
      if (current === request.current) setItems(result.items);
    } catch (reason) {
      if (current === request.current) setError(reason instanceof Error ? reason.message : "History could not be loaded.");
    } finally { if (current === request.current) setLoading(false); }
  }, [kind]);
  useEffect(() => {
    const timer = window.setTimeout(() => void load(), 0);
    const requests = request;
    return () => { window.clearTimeout(timer); requests.current++; };
  }, [load]);

  const filtered = items.filter((item) =>
    `${item.reference} ${item.title ?? ""} ${item.reason ?? ""} ${item.recipients.join(" ")}`.toLowerCase().includes(query.toLowerCase()) &&
    (status === "all" || (status === "resolved") === item.is_resolved));

  async function resolve() {
    if (!resolving || saving) return;
    setSaving(true); setError("");
    try {
      await apiRequest(`/api/sanctions/${resolving.id}/resolve`, { method: "POST" });
      setNotice(`${resolving.reference} was resolved.`); setResolving(null); await load();
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Resolution failed."); }
    finally { setSaving(false); }
  }

  return <AppShell activePath={`/${kind}`}>
    <header className="page-header"><div><p className="breadcrumb">{commendations ? "Growth" : "Compliance"} / {heading}</p><h1>{heading}</h1><p>{commendations ? "Recognize individual and team contributions with a traceable award." : "Record disciplinary actions and track their resolution."}</p></div>
      <button className="button button-primary" onClick={() => setIssuing(true)}><Plus size={17} />Issue {commendations ? "commendation" : "sanction"}</button></header>
    <section className="hierarchy-summary" aria-label={`${heading} summary`}>
      <div>{commendations ? <Award size={18} /> : <TriangleAlert size={18} />}<span><b>{items.length}</b><small>Recorded {kind}</small></span></div>
      <div><span><b>{commendations ? "3 per role" : items.filter((item) => !item.is_resolved).length}</b><small>{commendations ? "Maximum per employee" : "Active sanctions"}</small></span></div>
    </section>
    {notice && <p className="notice" role="status">{notice}</p>}
    {error && <div className="error-banner" role="alert">{error}<button className="button button-secondary" onClick={() => void load()}>Retry</button></div>}
    <section className="recognition-history">
      <div className="recognition-toolbar"><label>Search history<input aria-label="Search history" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Reference, recipient or details" /></label>
        {!commendations && <label>Status<select aria-label="Status" value={status} onChange={(event) => setStatus(event.target.value)}><option value="all">All statuses</option><option value="active">Active</option><option value="resolved">Resolved</option></select></label>}
        <button className="button button-secondary" aria-label="Refresh history" disabled={loading} onClick={() => void load()}><RefreshCw size={16} />Refresh</button></div>
      {loading ? <p role="status">Loading history...</p> : filtered.length === 0 ? <p className="empty-state">{query || status !== "all" ? "No matching records." : `No ${kind} have been recorded.`}</p> : <div className="recognition-records">{filtered.map((item) => <article className="recognition-record" key={item.id}>
        <div className="recognition-record-heading"><span className="badge">{item.reference}</span><time dateTime={item.issued_at}>{item.issued_at.slice(0, 10)}</time></div>
        <h2>{item.title ?? item.sanction_type?.replaceAll("_", " ")}</h2><p>{item.description ?? item.reason}</p>
        <p className="recognition-recipients">{item.recipients.join(", ")}</p>
        <footer><span>{commendations ? `Category ${item.category} · ${Math.abs(item.months_impact ?? 0)} months faster` : `${item.delay_months} month delay · ${item.is_resolved ? "Resolved" : "Active"}`}</span>
          {!commendations && !item.is_resolved && <button className="button button-secondary" onClick={() => { setError(""); setResolving(item); }}>Resolve</button>}</footer>
      </article>)}</div>}
    </section>
    {issuing && <IssueForm kind={kind} onClose={() => setIssuing(false)} onSaved={(reference, skipped) => { setIssuing(false); setNotice(`${reference} was issued.${skipped.length ? ` Skipped at limit: ${skipped.join(", ")}.` : ""}`); void load(); }} />}
    {resolving && <ResolveDialog record={resolving} saving={saving} onClose={() => setResolving(null)} onConfirm={() => void resolve()} error={error} />}
  </AppShell>;
}

function IssueForm({ kind, onClose, onSaved }: { kind: Kind; onClose: () => void; onSaved: (reference: string, skipped: string[]) => void }) {
  const commendations = kind === "commendations";
  const [employees, setEmployees] = useState<EmployeeOption[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [optionsError, setOptionsError] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [selected, setSelected] = useState<number[]>([]);
  const [team, setTeam] = useState(false);
  const [search, setSearch] = useState("");
  const dialog = useRef<HTMLElement>(null);
  const first = useRef<HTMLInputElement>(null);
  useModalFocus(dialog, first, onClose, saving);
  useEffect(() => {
    const controller = new AbortController();
    apiRequest<{ items: EmployeeOption[] }>("/api/recognition/options", { signal: controller.signal }).then((result) => {
      if (!controller.signal.aborted) { setEmployees(result.items); setLoaded(true); }
    }).catch((reason) => { if (!controller.signal.aborted) setOptionsError(reason instanceof Error ? reason.message : "Employees could not be loaded."); });
    return () => controller.abort();
  }, []);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving || !loaded || optionsError || !selected.length) return;
    const data = new FormData(event.currentTarget);
    setSaving(true); setError("");
    const payload = commendations ? { title: data.get("title"), description: data.get("details"), category: Number(data.get("category")), employee_ids: selected } :
      { employee_id: selected[0], sanction_type: data.get("sanction_type"), reason: data.get("details"), delay_months: Number(data.get("delay")) };
    try {
      const result = await apiRequest<{ reference: string; skipped?: string[] }>(`/api/${kind}`, { method: "POST", body: JSON.stringify(payload) });
      onSaved(result.reference, result.skipped ?? []);
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Issuance failed."); }
    finally { setSaving(false); }
  }
  return <div className="dialog-backdrop"><section className="form-dialog recognition-dialog" ref={dialog} role="dialog" aria-modal="true" aria-labelledby="issue-heading">
    <header className="form-dialog-header"><h2 id="issue-heading">Issue {commendations ? "commendation" : "sanction"}</h2><button className="icon-button" aria-label="Close" disabled={saving} onClick={onClose}><X size={18} /></button></header>
    <form onSubmit={(event) => void submit(event)}><div className="form-dialog-body recognition-form">
      {error && <p role="alert">{error}</p>}
      {commendations && <><label>Title<input ref={first} name="title" required maxLength={255} disabled={saving} /></label><label>Category<select name="category" disabled={saving}><option value="1">Category 1 · 1 month faster</option><option value="2">Category 2 · 3 months faster</option><option value="3">Category 3 · 6 months faster</option></select></label><label><input type="checkbox" checked={team} disabled={saving} onChange={(event) => { setTeam(event.target.checked); setSelected([]); }} /> Team award</label></>}
      {!commendations && <><label>Sanction type<select name="sanction_type" disabled={saving}>{["verbal_warning", "written_warning", "suspension", "final_warning"].map((type) => <option key={type} value={type}>{type.replaceAll("_", " ")}</option>)}</select></label><label>Delay in months<input ref={first} type="number" name="delay" min={1} max={12} defaultValue={1} required disabled={saving} /></label></>}
      <label>{commendations ? "Description" : "Reason"}<textarea name="details" required maxLength={10000} disabled={saving} /></label>
      <label>Search employees<input value={search} onChange={(event) => setSearch(event.target.value)} disabled={saving} /></label>
      {!loaded && !optionsError && <p role="status">Loading employees...</p>}{optionsError && <p role="alert">{optionsError} Close and reopen to retry.</p>}
      <fieldset className="recognition-picker" disabled={saving || !loaded || Boolean(optionsError)}><legend>{team ? "Select recipients" : "Select employee"}</legend>
        {employees.filter((employee) => `${employee.name} ${employee.employee_id}`.toLowerCase().includes(search.toLowerCase())).map((employee) => <label key={employee.id}><input type={team ? "checkbox" : "radio"} name="recipient" checked={selected.includes(employee.id)} disabled={commendations && !team && employee.commendation_count >= 3} onChange={(event) => setSelected(team ? event.target.checked ? [...selected, employee.id] : selected.filter((id) => id !== employee.id) : [employee.id])} /><span>{employee.name} <small>{employee.employee_id}{commendations ? ` · ${employee.commendation_count}/3 this role` : ""}</small></span></label>)}
        {loaded && !employees.length && <p>No eligible employees.</p>}
      </fieldset>
      {team && <p>Employees at the three-per-role limit will be skipped. All other recipients receive the same award.</p>}
    </div><footer className="form-actions"><button className="button button-secondary" type="button" disabled={saving} onClick={onClose}>Cancel</button><button className="button button-primary" type="submit" disabled={saving || !loaded || Boolean(optionsError) || !selected.length}>{saving ? "Issuing..." : "Issue"}</button></footer></form>
  </section></div>;
}

function ResolveDialog({ record, saving, onClose, onConfirm, error }: { record: RecordItem; saving: boolean; onClose: () => void; onConfirm: () => void; error: string }) {
  const dialog = useRef<HTMLElement>(null);
  const cancel = useRef<HTMLButtonElement>(null);
  useModalFocus(dialog, cancel, onClose, saving);
  return <div className="dialog-backdrop"><section className="form-dialog recognition-dialog" ref={dialog} role="alertdialog" aria-modal="true" aria-labelledby="resolve-heading"><div className="form-dialog-body"><h2 id="resolve-heading">Resolve sanction?</h2><p>Mark {record.reference} as resolved for {record.recipients.join(", ")}. Its delay will no longer apply.</p>{error && <p role="alert">{error}</p>}</div><footer className="form-actions"><button ref={cancel} className="button button-secondary" onClick={onClose} disabled={saving}>Cancel</button><button className="button button-primary" onClick={onConfirm} disabled={saving}>{saving ? "Resolving..." : "Resolve sanction"}</button></footer></section></div>;
}
