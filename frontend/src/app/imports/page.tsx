"use client";

import { ChangeEvent, useEffect, useRef, useState } from "react";
import { Check, FileSpreadsheet, ListChecks, Upload } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { RequireAuth } from "@/components/auth-provider";
import { apiDownload, apiRequest } from "@/lib/api";
import { useLanguage } from "@/components/language-provider";
import "./imports-parity.css";

type RowResult = { row: number; name?: string; status: string; errors: string[]; employee_reference?: string };
type Preview = { total: number; valid: number; results: RowResult[] };
type Job = { id: string; state: string; total: number; processed: number; succeeded: number; failed: number; error: string | null; created_at: string; updated_at: string; results?: RowResult[] };
type Options = { titles: { id: number; label: string }[]; org_units: { id: number; label: string }[]; managers: { id: number; label: string }[] };
const terminal = (job: Job) => ["completed", "completed_with_errors", "cancelled", "expired", "purged"].includes(job.state);
type Upload = { csv_text: string } | { xlsx_base64: string };
type Policy = { upload_retention_days: number; result_retention_days: number; automatic_recovery: boolean };

export default function ImportsPage() { return <RequireAuth><ImportsWorkspace /></RequireAuth>; }

function ImportsWorkspace() {
  const { t, language } = useLanguage();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [options, setOptions] = useState<Options | null>(null);
  const [selectedId, setSelectedId] = useState("");
  const [pollRevision, setPollRevision] = useState(0);
  const [job, setJob] = useState<Job | null>(null);
  const [upload, setUpload] = useState<Upload | null>(null);
  const [policy, setPolicy] = useState<Policy | null>(null);
  const [templateKind, setTemplateKind] = useState("onboarding");
  const [jobsPage, setJobsPage] = useState(1);
  const [jobsTotal, setJobsTotal] = useState(0);
  const [jobsRevision, setJobsRevision] = useState(0);
  const [fileName, setFileName] = useState("");
  const [key, setKey] = useState("");
  const [preview, setPreview] = useState<Preview | null>(null);
  const [acknowledged, setAcknowledged] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const fileSequence = useRef(0);
  const mutation = useRef(0);

  useEffect(() => {
    const controller = new AbortController();
    apiRequest<{ items: Job[]; total: number }>(`/api/imports?page=${jobsPage}`, { signal: controller.signal })
      .then(async (result) => {
        const choices = await apiRequest<Options>("/api/employees/options", { signal: controller.signal });
        const limits = await apiRequest<Policy>("/api/imports/policy", { signal: controller.signal });
        if (!controller.signal.aborted) { setJobs(result.items); setJobsTotal(result.total); setOptions(choices); setPolicy(limits); }
      })
      .catch((reason) => { if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : "Imports could not be loaded."); });
    return () => controller.abort();
  }, [jobsPage, jobsRevision]);

  useEffect(() => {
    if (!selectedId) return;
    const controller = new AbortController(); let timer: ReturnType<typeof setTimeout> | undefined;
    async function poll() {
      const revision = mutation.current;
      try {
        const result = await apiRequest<Job>(`/api/imports/${selectedId}`, { signal: controller.signal });
        if (controller.signal.aborted || revision !== mutation.current) return;
        setJob(result);
        setJobs((current) => current.map((item) => item.id === result.id ? result : item));
        if (!terminal(result)) timer = setTimeout(() => void poll(), 1500);
      } catch (reason) { if (!controller.signal.aborted && revision === mutation.current) setError(reason instanceof Error ? reason.message : "Job status could not be loaded. Select the job to retry polling."); }
    }
    void poll();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [selectedId, pollRevision]);

  async function chooseFile(event: ChangeEvent<HTMLInputElement>) {
    const sequence = ++fileSequence.current;
    const file = event.target.files?.[0];
    setPreview(null); setAcknowledged(false); setUpload(null); setFileName(""); setError("");
    if (!file) return;
    if (file.size > 1_000_000) { setError("Choose a CSV or XLSX file of at most 1 MB."); return; }
    try {
      let payload: Upload;
      if (file.name.toLowerCase().endsWith(".xlsx")) {
        const bytes = new Uint8Array(await file.arrayBuffer());
        const chunks: string[] = [];
        for (let index = 0; index < bytes.length; index += 32768) chunks.push(String.fromCharCode(...bytes.subarray(index, index + 32768)));
        payload = { xlsx_base64: btoa(chunks.join("")) };
      } else if (file.name.toLowerCase().endsWith(".csv")) payload = { csv_text: await file.text() };
      else { setError("Choose a CSV or XLSX file."); return; }
      if (sequence === fileSequence.current) { setUpload(payload); setFileName(file.name); setKey(crypto.randomUUID()); }
    } catch { if (sequence === fileSequence.current) setError("The selected file could not be read."); }
  }

  async function validate() {
    if (!upload || busy) return;
    setBusy(true); setError(""); setPreview(null); setAcknowledged(false);
    try { setPreview(await apiRequest<Preview>("/api/imports/preview", { method: "POST", body: JSON.stringify(upload) })); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Validation failed."); }
    finally { setBusy(false); }
  }

  async function submit() {
    if (!preview?.valid || !acknowledged || busy) return;
    setBusy(true); setError("");
    try {
      const result = await apiRequest<Job>("/api/imports", { method: "POST", body: JSON.stringify({ ...upload, idempotency_key: key }) });
      setJob(result); setSelectedId(result.id); setPreview(null); setAcknowledged(false);
      setJobsPage(1); setJobsRevision((current) => current + 1);
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Import could not be submitted. Retry uses the same request key."); }
    finally { setBusy(false); }
  }

  async function resume() {
    if (!job || busy) return;
    setBusy(true); setError(""); mutation.current += 1;
    try {
      const result = await apiRequest<Job>(`/api/imports/${job.id}/resume`, { method: "POST" });
      setJob(result); setSelectedId(result.id); setPollRevision((current) => current + 1);
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Import could not be resumed."); }
    finally { setBusy(false); setPollRevision((current) => current + 1); }
  }

  async function template(format: "csv" | "xlsx" = "csv") {
    setError("");
    try { const blob = await apiDownload(`/api/imports/template?kind=${templateKind}&format=${format}`); const url = URL.createObjectURL(blob); const link = document.createElement("a"); link.href = url; link.download = `myhr-import-template.${format}`; link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Template could not be downloaded."); }
  }

  async function jobAction(action: "cancel" | "purge") {
    if (!job || busy) return;
    setBusy(true); setError(""); mutation.current += 1;
    try { const result = await apiRequest<Job>(`/api/imports/${job.id}/${action}`, { method: "POST" }); setJob(result); setPollRevision((current) => current + 1); setJobsRevision((current) => current + 1); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Job could not be updated."); }
    finally { setBusy(false); setPollRevision((current) => current + 1); }
  }

  async function downloadResults() {
    if (!job) return;
    try { const blob = await apiDownload(`/api/imports/${job.id}/results?language=${language}`); const url = URL.createObjectURL(blob); const link = document.createElement("a"); link.href = url; link.download = `myhr-import-${job.id}-results.csv`; link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Results could not be downloaded."); }
  }

  const step = job ? 3 : preview ? 2 : 1;

  return <AppShell activePath="/imports">
    <div className="imports-page">
    <header className="page-header"><div><h1>{t("Import employees")}</h1><p>{t("Bulk import employee records from CSV or Excel files.")}</p></div></header>

    <div className="import-stepper" aria-label={t("Import steps")}>
      <div className={`import-step ${step === 1 ? "active" : step > 1 ? "done" : ""}`}><span className="step-dot">{step > 1 ? <Check size={16} /> : "1"}</span><span className="step-label">{t("Upload File")}</span></div>
      <div className={`import-step-line ${step > 1 ? "done" : ""}`} />
      <div className={`import-step ${step === 2 ? "active" : step > 2 ? "done" : ""}`}><span className="step-dot">{step > 2 ? <Check size={16} /> : "2"}</span><span className="step-label">{t("Validate Data")}</span></div>
      <div className={`import-step-line ${step > 2 ? "done" : ""}`} />
      <div className={`import-step ${step === 3 ? "active" : ""}`}><span className="step-dot">3</span><span className="step-label">{t("Complete")}</span></div>
    </div>

    {policy && <p className="import-notice">{t("Inactive uploads expire after {uploadDays} days. Saved row results are purged after {resultDays} days; audit entries and counts remain.", { uploadDays: policy.upload_retention_days, resultDays: policy.result_retention_days })} {t(policy.automatic_recovery ? "Automatic restart recovery is enabled." : "Automatic recovery is disabled in this environment.")}</p>}
    {error && <p role="alert">{t(error)}</p>}
    {!options && !error && <p role="status">{t("Loading import workspace...")}</p>}
    {options && <>
      <div className="import-upload-grid">
        <section className="import-card">
          <h2>{t("Upload Employee Data File")}</h2>
          <p className="card-sub">{t("Supported formats: CSV, XLSX. Up to 500 rows and 1 MB.")}</p>
          <div className="import-upload-actions">
            <label>{t("Employee CSV or XLSX")}<input type="file" accept=".csv,.xlsx,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" disabled={busy} onChange={(event) => void chooseFile(event)} /></label>
            <label>{t("Template format")}<select value={templateKind} onChange={(event) => setTemplateKind(event.target.value)}><option value="onboarding">{t("Desktop onboarding")}</option><option value="employee">{t("Existing relationship IDs")}</option></select></label>
            <button type="button" className="button button-secondary" onClick={() => void template()}>{t("Download CSV template")}</button>
            <button type="button" className="button button-secondary" onClick={() => void template("xlsx")}>{t("Download XLSX template")}</button>
          </div>
          {fileName && <p className="import-filename">{fileName}</p>}
          <button className="button button-primary" style={{ marginTop: "18px" }} disabled={!upload || busy} onClick={() => void validate()}>{t("Validate file")}</button>
          <details style={{ marginTop: "18px" }}><summary>{t("Relationship IDs for this organization")}</summary><div className="import-choices">{([["Titles (title_id)", options.titles], ["Organization units (org_unit_id)", options.org_units], ["Managers (reports_to_id)", options.managers]] as const).map(([label, items]) => <div key={label}><h3>{t(label)}</h3><ul>{items.map((item) => <li key={item.id}><b>{item.id}</b> · {item.label}</li>)}</ul></div>)}</div></details>
        </section>
        <div className="import-side">
          <div className="desktop-info-box import-help"><h3><ListChecks size={16} /> {t("Required Columns")}</h3><p>{t("Onboarding requires first_name, last_name, department, degree, position, join_date (YYYY-MM-DD) and base_salary. Degree selects the starting title; named division/department/unit/team paths are created. Alternatively, supply title_id and existing relationship IDs.")}</p></div>
          <div className="desktop-info-box warning import-help"><h3><FileSpreadsheet size={16} /> {t("Data Cleaning Guide")}</h3><p>{t("Supply a unique employee_id or receive an atomic reference. Managers may appear anywhere in the file via manager_employee_id or manager_work_email. Missing, inactive, ambiguous and cyclic manager references are rejected. Existing employees are never overwritten; blank optional fields are omitted.")}</p></div>
        </div>
      </div>

      {preview && <section className="import-results-card"><h2>{t("Validation Results")}</h2><p>{t("{valid} of {total} rows valid at preview. Relationships and duplicates are checked again during import.", { valid: preview.valid, total: preview.total })}</p><Results rows={preview.results} /><label className="import-ack"><input type="checkbox" checked={acknowledged} onChange={(event) => setAcknowledged(event.target.checked)} />{t("Import valid rows independently. Successful rows stay committed when another row fails.")}</label><button className="button button-primary" disabled={!acknowledged || !preview.valid || busy} onClick={() => void submit()}>{t("Start background import")}</button></section>}

      <section className="import-jobs-card"><h2>{t("Recent import jobs")}</h2><p>{t("{total} jobs / Page {page}. Select a job to inspect results and poll its progress.", { total: jobsTotal, page: jobsPage })}</p>{!jobs.length && <p>{t("No import jobs yet.")}</p>}<div className="import-job-list">{jobs.map((item) => <button className="button button-secondary" key={item.id} disabled={busy} onClick={() => { setJob(null); setSelectedId(item.id); setPollRevision((current) => current + 1); }} aria-label={t("Inspect import {id}", { id: item.id })}>{item.created_at.replace("T", " ")} · {t(item.state.replaceAll("_", " "))} · {item.processed}/{item.total}</button>)}</div><nav className="audit-actions" aria-label={t("Import job pages")}><button className="button button-secondary" disabled={jobsPage === 1} onClick={() => setJobsPage(jobsPage - 1)}>{t("Previous jobs")}</button><button className="button button-secondary" disabled={jobsPage * 20 >= jobsTotal} onClick={() => setJobsPage(jobsPage + 1)}>{t("Next jobs")}</button></nav></section>
    </>}
    {job && <section className="import-progress-card" aria-label={t("Import job status")}><h2><Upload size={18} style={{ verticalAlign: "-3px", marginInlineEnd: "8px" }} />{t("Import progress")}</h2><p className="import-job-id">{t("Job {id}", { id: job.id })}</p><p role="status">{t("{state} \u00b7 {processed}/{total} processed \u00b7 {succeeded} imported \u00b7 {failed} invalid", { state: t(job.state.replaceAll("_", " ")), processed: job.processed, total: job.total, succeeded: job.succeeded, failed: job.failed })}</p><progress value={job.processed} max={job.total} aria-label={t("Import progress")} /><p className="import-notice">{t("Each result is saved with its employee and audit entry. Interrupted jobs resume from the last saved row. Completed invalid rows are not retried; correct them and submit a new file.")}</p>{job.error && <p role="alert">{job.error}</p>}{!terminal(job) && <button className="button button-secondary" disabled={busy} onClick={() => void resume()}>{t("Resume stalled import")}</button>}<p className="import-notice">{t(policy?.automatic_recovery ? "Jobs recover automatically after a restart or temporary worker interruption." : policy ? "Automatic recovery is disabled in this environment. Use manual resume for interrupted jobs." : "Automatic recovery status is unavailable. Use manual resume for interrupted jobs.")} {t("Manual resume requires the submitting administrator; cancellation is available to an organization administrator and preserves all committed employees.")}</p><div className="audit-actions">{!terminal(job) && <button className="button button-secondary" disabled={busy} onClick={() => void jobAction("cancel")}>{t("Cancel remaining rows")}</button>}{terminal(job) && job.state !== "purged" && <button className="button button-secondary" disabled={busy} onClick={() => void jobAction("purge")}>{t("Purge saved row details")}</button>}{!!job.results?.length && <button className="button button-secondary" onClick={() => void downloadResults()}>{t("Download row results")}</button>}</div>{job.state === "purged" && <p className="import-notice">{t("Saved row details have been purged. Audit entries, counts and request identity are retained.")}</p>}<Results rows={job.results || []} /></section>}
    </div>
  </AppShell>;
}

function Results({ rows }: { rows: RowResult[] }) {
  const { t } = useLanguage();
  return <div className="report-table"><div><table><thead><tr><th>{t("Row")}</th><th>{t("Employee / reference")}</th><th>{t("Status")}</th><th>{t("Details")}</th></tr></thead><tbody>{rows.map((row) => <tr key={row.row}><td>{row.row}</td><td>{row.name || row.employee_reference || "—"}</td><td>{t(row.status)}</td><td>{row.errors.join("; ") || t(row.status === "imported" ? "Saved" : "Ready")}</td></tr>)}</tbody></table></div></div>;
}
