"use client";
import { FormEvent, useEffect, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { RequireAuth } from "@/components/auth-provider";
import { PromotionRulesPanel } from "@/components/promotion-rules-panel";
import { ReportsPanel } from "@/components/reports-panel";
import { SettingsPolicyPanel } from "@/components/settings-policy-panel";
import { useLanguage } from "@/components/language-provider";
import { apiDownload, apiRequest } from "@/lib/api";
import "./settings-parity.css";

type Settings = { name: string; subtitle: string; address: string; fiscal_start: string; timezone: string; revision: number };
type User = { id: number; username: string; full_name: string; role: "admin" | "hr_officer"; is_active: boolean; linked: boolean; revision: string };
type Tab = "general" | "summary" | "levels" | "salary" | "rules" | "increments" | "users" | "reports";
const TABS: { id: Tab; label: string }[] = [
  { id: "general", label: "General" },
  { id: "summary", label: "Policy Summary" },
  { id: "levels", label: "Level Management" },
  { id: "salary", label: "Salary ranges" },
  { id: "rules", label: "Promotion rules" },
  { id: "increments", label: "Annual Increment" },
  { id: "users", label: "Users" },
  { id: "reports", label: "Database" },
];
export default function SettingsPage() { return <RequireAuth><Workspace /></RequireAuth>; }
function Workspace() {
  const { t } = useLanguage();
  const [tab, setTab] = useState<Tab>("general");
  const [settings, setSettings] = useState<Settings | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [names, setNames] = useState<Record<number, string>>({});
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [invitation, setInvitation] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    Promise.all([apiRequest<Settings>("/api/settings", { signal: controller.signal }), apiRequest<{items: User[]}>("/api/settings/users", { signal: controller.signal })])
      .then(([organization, profiles]) => { if (!controller.signal.aborted) { setSettings(organization); setUsers(profiles.items); } })
      .catch(reason => { if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : "Settings could not be loaded."); });
    return () => controller.abort();
  }, []);
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!settings || busy) return;
    setBusy(true); setError(""); setMessage("");
    try { setSettings(await apiRequest<Settings>("/api/settings", { method: "PUT", body: JSON.stringify(settings) })); window.dispatchEvent(new Event("myhr-branding-changed")); setMessage("Organization settings saved."); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Settings could not be saved."); }
    finally { setBusy(false); }
  }
  async function update(user: User, changes: Partial<User>) {
    if (busy) return; setBusy(true); setError(""); setMessage("");
    try {
      const updated = await apiRequest<User>(`/api/settings/users/${user.id}`, { method: "PUT", body: JSON.stringify({ full_name: user.full_name, role: user.role, is_active: user.is_active, ...changes, revision: user.revision }) });
      setUsers(current => current.map(item => item.id === updated.id ? updated : item)); setMessage("User updated.");
    } catch (reason) { setError(reason instanceof Error ? reason.message : "User could not be updated."); }
    finally { setBusy(false); }
  }
  async function invite(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (busy) return;
    const form = event.currentTarget; const data = new FormData(form);
    setBusy(true); setError(""); setInvitation("");
    try {
      const result = await apiRequest<{id: string; token: string}>("/api/settings/invitations", { method: "POST", body: JSON.stringify({ email: data.get("email"), full_name: data.get("full_name"), role: data.get("role") }) });
      setInvitation(`${window.location.origin}/accept-invitation#${result.id}.${result.token}`); form.reset();
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Invitation could not be created."); }
    finally { setBusy(false); }
  }
  async function exportEmployees() {
    if (busy) return;
    setBusy(true); setError("");
    try { const file = await apiDownload("/api/employees/export.csv"); const url = URL.createObjectURL(file); const link = document.createElement("a"); link.href = url; link.download = "myhr-employees.csv"; link.click(); window.setTimeout(() => URL.revokeObjectURL(url), 1000); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Export failed."); }
    finally { setBusy(false); }
  }
  return <AppShell activePath="/settings"><div className="settings-page"><header className="page-header"><div><h1>{t("Settings")}</h1><p>{t("Manage your organization and its linked accounts.")}</p></div></header>
    <div className="progression-tabs" role="tablist" aria-label={t("Settings sections")}>{TABS.map(({ id, label }) => <button key={id} role="tab" aria-selected={tab === id} aria-controls="settings-panel" id={`settings-tab-${id}`} onClick={() => setTab(id)}>{t(label)}</button>)}</div>
    <section role="tabpanel" id="settings-panel" aria-labelledby={`settings-tab-${tab}`}>
      {tab === "general" && <>
        {error && <p role="alert">{t(error)}</p>}{message && <p role="status">{t(message)}</p>}
        {settings && <div className="settings-general-grid">
          <form className="settings-card settings-form" onSubmit={save}><h2>{t("Organization Information")}</h2>
            {([["name", "Organization name"], ["subtitle", "Subtitle"], ["address", "Address"], ["fiscal_start", "Fiscal year start (MM-DD)"], ["timezone", "Timezone"]] as const).map(([key, label]) => <label key={key}>{t(label)}<input required={key !== "address"} value={settings[key]} onChange={event => setSettings({ ...settings, [key]: event.target.value })} /></label>)}
            <button className="button button-primary" disabled={busy}>{t("Save organization settings")}</button></form>
          <div className="settings-info settings-general-info"><h3>{t("Branding Update")}</h3><p>{t("Changes to the organization name and subtitle update the sidebar brand and reports immediately after saving.")}</p></div>
        </div>}
      </>}
      {tab === "summary" && <SettingsPolicyPanel key="summary" mode="summary" />}
      {tab === "levels" && <SettingsPolicyPanel key="levels" mode="levels" />}
      {tab === "salary" && <SettingsPolicyPanel key="salary" mode="salary" />}
      {tab === "increments" && <SettingsPolicyPanel key="increments" mode="increments" />}
      {tab === "rules" && settings && <PromotionRulesPanel />}
      {tab === "reports" && <>{error && <p role="alert">{error}</p>}<section className="settings-card"><h2>{t("Export All Employees")}</h2><button className="button button-secondary" type="button" disabled={busy} onClick={() => void exportEmployees()}>{t("Export Employees CSV")}</button></section><ReportsPanel /></>}
      {tab === "users" && <>
        {error && <p role="alert">{t(error)}</p>}{message && <p role="status">{t(message)}</p>}
        {settings && <div className="settings-users-grid">
          <section className="settings-card"><h2>{t("Users")}</h2><p className="settings-card-sub">{t("Sign-in accounts are managed through Supabase Auth. Invitees sign in with their verified email to join this organization.")}</p>
            <div className="settings-table-scroll"><table className="settings-users-table"><thead><tr><th>{t("User")}</th><th>{t("Role")}</th><th>{t("Status")}</th><th>{t("Action")}</th></tr></thead><tbody>{users.map(user => <tr key={user.id}><td><input className="settings-inline-input" aria-label={t("Full name for {username}", { username: user.username })} maxLength={255} value={names[user.id] ?? user.full_name} onChange={event => setNames(current => ({...current, [user.id]: event.target.value}))} /><small className="settings-username">{user.username}</small><button className="button button-secondary settings-save-name" disabled={busy || !(names[user.id] ?? "").trim() || names[user.id] === user.full_name} onClick={() => void update(user, { full_name: names[user.id].trim() })}>{t("Save name")}</button></td><td><select aria-label={t("Role for {username}", { username: user.username })} value={user.role} disabled={busy} onChange={event => void update(user, { role: event.target.value as User["role"] })}><option value="admin">{t("Administrator")}</option><option value="hr_officer">{t("HR officer")}</option></select></td><td><span className={`settings-status ${user.is_active ? "is-active" : "is-inactive"}`}>{t(user.is_active ? "Active" : "Inactive")}</span>{!user.linked && <small className="settings-unlinked">{t("Not linked")}</small>}</td><td><button className="button button-secondary" disabled={busy} onClick={() => void update(user, { is_active: !user.is_active })}>{t(user.is_active ? "Deactivate" : "Reactivate")}</button></td></tr>)}</tbody></table></div>
          </section>
          <form className="settings-card settings-invite-form" onSubmit={invite}><h2>{t("Invite a user")}</h2><p className="settings-card-sub">{t("Create a single-use link and share it with the intended user. It expires in 48 hours.")}</p><label>{t("Email")}<input name="email" type="email" dir="ltr" required maxLength={255} /></label><label>{t("Full name")}<input name="full_name" required maxLength={255} /></label><label>{t("Role")}<select name="role"><option value="hr_officer">{t("HR officer")}</option><option value="admin">{t("Administrator")}</option></select></label><button className="button button-primary" disabled={busy}>{t("Create invitation")}</button>{invitation && <label>{t("Invitation link")}<input dir="ltr" readOnly value={invitation} onFocus={event => event.currentTarget.select()} /></label>}</form>
        </div>}
      </>}
    </section>
  </div></AppShell>;
}
