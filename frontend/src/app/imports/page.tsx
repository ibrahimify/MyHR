"use client";

import { ChangeEvent, useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { RequireAuth } from "@/components/auth-provider";
import { apiDownload, apiRequest } from "@/lib/api";

type RowResult = { row: number; name?: string; status: string; errors: string[]; employee_reference?: string };
type Preview = { total: number; valid: number; results: RowResult[] };
type Job = { id: string; state: string; total: number; processed: number; succeeded: number; failed: number; error: string | null; created_at: string; updated_at: string; results?: RowResult[] };
type Options = { titles: { id: number; label: string }[]; org_units: { id: number; label: string }[]; managers: { id: number; label: string }[] };
const terminal = (job: Job) => ["completed", "completed_with_errors", "interrupted"].includes(job.state);

export default function ImportsPage() { return <RequireAuth><ImportsWorkspace /></RequireAuth>; }

function ImportsWorkspace() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [options, setOptions] = useState<Options | null>(null);
  const [selectedId, setSelectedId] = useState("");
  const [pollRevision, setPollRevision] = useState(0);
  const [job, setJob] = useState<Job | null>(null);
  const [csv, setCsv] = useState("");
  const [fileName, setFileName] = useState("");
  const [key, setKey] = useState("");
  const [preview, setPreview] = useState<Preview | null>(null);
  const [acknowledged, setAcknowledged] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const fileSequence = useRef(0);

  useEffect(() => {
    const controller = new AbortController();
    apiRequest<{ items: Job[] }>("/api/imports", { signal: controller.signal })
      .then(async (result) => {
        const choices = await apiRequest<Options>("/api/employees/options", { signal: controller.signal });
        if (!controller.signal.aborted) { setJobs(result.items); setOptions(choices); }
      })
      .catch((reason) => { if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : "Imports could not be loaded."); });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    const controller = new AbortController(); let timer: ReturnType<typeof setTimeout> | undefined;
    async function poll() {
      try {
        const result = await apiRequest<Job>(`/api/imports/${selectedId}`, { signal: controller.signal });
        if (controller.signal.aborted) return;
        setJob(result);
        setJobs((current) => [result, ...current.filter((item) => item.id !== result.id)].slice(0, 20));
        if (!terminal(result)) timer = setTimeout(() => void poll(), 1500);
      } catch (reason) { if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : "Job status could not be loaded. Select the job to retry polling."); }
    }
    void poll();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [selectedId, pollRevision]);

  async function chooseFile(event: ChangeEvent<HTMLInputElement>) {
    const sequence = ++fileSequence.current;
    const file = event.target.files?.[0];
    setPreview(null); setAcknowledged(false); setCsv(""); setFileName(""); setError("");
    if (!file) return;
    if (file.size > 1_000_000) { setError("Choose a CSV file of at most 1 MB."); return; }
    try {
      const content = await file.text();
      if (sequence === fileSequence.current) { setCsv(content); setFileName(file.name); setKey(crypto.randomUUID()); }
    } catch { if (sequence === fileSequence.current) setError("The selected file could not be read."); }
  }

  async function validate() {
    if (!csv || busy) return;
    setBusy(true); setError(""); setPreview(null); setAcknowledged(false);
    try { setPreview(await apiRequest<Preview>("/api/imports/preview", { method: "POST", body: JSON.stringify({ csv_text: csv }) })); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Validation failed."); }
    finally { setBusy(false); }
  }

  async function submit() {
    if (!preview?.valid || !acknowledged || busy) return;
    setBusy(true); setError("");
    try {
      const result = await apiRequest<Job>("/api/imports", { method: "POST", body: JSON.stringify({ csv_text: csv, idempotency_key: key }) });
      setJob(result); setSelectedId(result.id); setPreview(null); setAcknowledged(false);
      setJobs((current) => [result, ...current.filter((item) => item.id !== result.id)].slice(0, 20));
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Import could not be submitted. Retry uses the same request key."); }
    finally { setBusy(false); }
  }

  async function resume() {
    if (!job || busy) return;
    setBusy(true); setError("");
    try {
      const result = await apiRequest<Job>(`/api/imports/${job.id}/resume`, { method: "POST" });
      setJob(result); setSelectedId(result.id); setPollRevision((current) => current + 1);
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Import could not be resumed."); }
    finally { setBusy(false); }
  }

  async function template() {
    setError("");
    try { const blob = await apiDownload("/api/imports/template"); const url = URL.createObjectURL(blob); const link = document.createElement("a"); link.href = url; link.download = "myhr-import-template.csv"; link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Template could not be downloaded."); }
  }

  return <AppShell activePath="/imports">
    <header className="page-header"><div><p className="breadcrumb">Data / Import</p><h1>Import employees</h1><p>Validate a CSV, then follow each row as it imports in the background.</p></div></header>
    {error && <p role="alert">{error}</p>}
    {!options && !error && <p role="status">Loading import workspace...</p>}
    {options && <>
      <section className="recognition-history recognition-form">
        <div className="dashboard-panel-heading"><h2>1. Prepare employee data</h2><button className="button button-secondary" onClick={() => void template()}>Download CSV template</button></div>
        <p>Up to 500 rows and 1 MB. Required: first_name, last_name, degree, position, join_date (YYYY-MM-DD), base_salary and title_id. IDs below belong to your organization. Blank optional fields are omitted.</p>
        <p>Each employee receives a new reference. Existing work emails and repeated emails are rejected; existing employees are never overwritten. Use title_id, org_unit_id and reports_to_id to reference existing records. Create managers before their reports. Desktop onboarding files with department names, custom employee IDs or historical commendations, sanctions and performance columns must be converted to this template; unsupported columns are rejected.</p>
        <details><summary>Relationship IDs for this organization</summary><div className="import-choices">{([["Titles (title_id)", options.titles], ["Organization units (org_unit_id)", options.org_units], ["Managers (reports_to_id)", options.managers]] as const).map(([label, items]) => <div key={label}><h3>{label}</h3><ul>{items.map((item) => <li key={item.id}><b>{item.id}</b> · {item.label}</li>)}</ul></div>)}</div></details>
        <label>Employee CSV<input type="file" accept=".csv,text/csv" disabled={busy} onChange={(event) => void chooseFile(event)} /></label>
        {fileName && <p>{fileName}</p>}
        <button className="button button-primary" disabled={!csv || busy} onClick={() => void validate()}>Validate file</button>
      </section>
      {preview && <section className="recognition-history report-preview"><h2>2. Review validation</h2><p>{preview.valid} of {preview.total} rows valid at preview. Relationships and duplicates are checked again during import.</p><Results rows={preview.results} /><label className="import-ack"><input type="checkbox" checked={acknowledged} onChange={(event) => setAcknowledged(event.target.checked)} />Import valid rows independently. Successful rows stay committed when another row fails.</label><button className="button button-primary" disabled={!acknowledged || !preview.valid || busy} onClick={() => void submit()}>Start background import</button></section>}
      <section className="recognition-history report-preview"><h2>Recent import jobs</h2><p>Latest 20 jobs. Select a job to inspect results and poll its progress.</p>{!jobs.length && <p>No import jobs yet.</p>}<div className="import-job-list">{jobs.map((item) => <button className="button button-secondary" key={item.id} onClick={() => { setJob(null); setSelectedId(item.id); setPollRevision((current) => current + 1); }} aria-label={`Inspect import ${item.id}`}>{item.created_at.replace("T", " ")} · {item.state.replaceAll("_", " ")} · {item.processed}/{item.total}</button>)}</div></section>
    </>}
    {job && <section className="recognition-history report-preview" aria-label="Import job status"><h2>Import progress</h2><p className="import-job-id">Job {job.id}</p><p role="status">{job.state.replaceAll("_", " ")} · {job.processed}/{job.total} processed · {job.succeeded} imported · {job.failed} invalid</p><progress value={job.processed} max={job.total} aria-label="Import progress" /><p>Each result is saved with its employee and audit entry. Interrupted jobs resume from the last saved row. Completed invalid rows are not retried; correct them and submit a new file.</p>{job.error && <p role="alert">{job.error}</p>}{!job.state.startsWith("completed") && <button className="button button-secondary" disabled={busy} onClick={() => void resume()}>Resume stalled import</button>}<p>Resume requires the submitting administrator. For a running job, wait at least 60 seconds without progress.</p><Results rows={job.results || []} /></section>}
  </AppShell>;
}

function Results({ rows }: { rows: RowResult[] }) {
  return <div className="report-table"><div><table><thead><tr><th>Row</th><th>Employee / reference</th><th>Status</th><th>Details</th></tr></thead><tbody>{rows.map((row) => <tr key={row.row}><td>{row.row}</td><td>{row.name || row.employee_reference || "—"}</td><td>{row.status}</td><td>{row.errors.join("; ") || "Ready"}</td></tr>)}</tbody></table></div></div>;
}
