"use client";
import { FormEvent, useEffect, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { RequireAuth } from "@/components/auth-provider";
import { PromotionRulesPanel } from "@/components/promotion-rules-panel";
import { ReportsPanel } from "@/components/reports-panel";
import { TitlesPanel } from "@/components/titles-panel";
import { apiRequest } from "@/lib/api";

type Settings = { name: string; subtitle: string; address: string; fiscal_start: string; timezone: string; revision: number };
type User = { id: number; username: string; full_name: string; role: "admin" | "hr_officer"; is_active: boolean; linked: boolean; revision: string };
type Tab = "general" | "salary" | "rules" | "reports" | "users";
const TABS: { id: Tab; label: string }[] = [
  { id: "general", label: "General" },
  { id: "salary", label: "Salary ranges" },
  { id: "rules", label: "Promotion rules" },
  { id: "reports", label: "Reports" },
  { id: "users", label: "Users" },
];
export default function SettingsPage() { return <RequireAuth><Workspace /></RequireAuth>; }
function Workspace() {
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
  return <AppShell activePath="/settings"><header className="page-header"><div><p className="breadcrumb">System / Settings</p><h1>Organization settings</h1><p>Manage your organization and its linked accounts.</p></div></header>
    <div className="progression-tabs" role="tablist" aria-label="Settings sections">{TABS.map(({ id, label }) => <button key={id} role="tab" aria-selected={tab === id} aria-controls="settings-panel" id={`settings-tab-${id}`} onClick={() => setTab(id)}>{label}</button>)}</div>
    <section role="tabpanel" id="settings-panel" aria-labelledby={`settings-tab-${tab}`}>
      {tab === "general" && <>
        {error && <p role="alert">{error}</p>}{message && <p role="status">{message}</p>}
        {settings && <form className="recognition-history recognition-form" onSubmit={save}><h2>Organization information</h2>
          {([["name", "Organization name"], ["subtitle", "Subtitle"], ["address", "Address"], ["fiscal_start", "Fiscal year start (MM-DD)"], ["timezone", "Timezone"]] as const).map(([key, label]) => <label key={key}>{label}<input required={key !== "address"} value={settings[key]} onChange={event => setSettings({ ...settings, [key]: event.target.value })} /></label>)}
          <button className="button button-primary" disabled={busy}>Save organization settings</button></form>}
      </>}
      {tab === "salary" && <TitlesPanel />}
      {tab === "rules" && settings && <PromotionRulesPanel />}
      {tab === "reports" && <ReportsPanel />}
      {tab === "users" && <>
        {error && <p role="alert">{error}</p>}{message && <p role="status">{message}</p>}
        {settings && <><section className="recognition-history"><h2>Users</h2><p>Sign-in accounts are managed through Supabase Auth. Invitees sign in with their verified email to join this organization.</p>
          <div className="report-table"><div><table><thead><tr><th>User</th><th>Role</th><th>Status</th><th>Action</th></tr></thead><tbody>{users.map(user => <tr key={user.id}><td><input aria-label={`Full name for ${user.username}`} maxLength={255} value={names[user.id] ?? user.full_name} onChange={event => setNames(current => ({...current, [user.id]: event.target.value}))} /><br /><small>{user.username}</small><br /><button className="button button-secondary" disabled={busy || !(names[user.id] ?? "").trim() || names[user.id] === user.full_name} onClick={() => void update(user, { full_name: names[user.id].trim() })}>Save name</button></td><td><select aria-label={`Role for ${user.username}`} value={user.role} disabled={busy} onChange={event => void update(user, { role: event.target.value as User["role"] })}><option value="admin">Administrator</option><option value="hr_officer">HR officer</option></select></td><td>{user.is_active ? "Active" : "Inactive"}{!user.linked && " · Not linked"}</td><td><button className="button button-secondary" disabled={busy} onClick={() => void update(user, { is_active: !user.is_active })}>{user.is_active ? "Deactivate" : "Reactivate"}</button></td></tr>)}</tbody></table></div></div></section>
        <form className="recognition-history recognition-form" onSubmit={invite}><h2>Invite a user</h2><p>Create a single-use link and share it with the intended user. It expires in 48 hours.</p><label>Email<input name="email" type="email" required maxLength={255} /></label><label>Full name<input name="full_name" required maxLength={255} /></label><label>Role<select name="role"><option value="hr_officer">HR officer</option><option value="admin">Administrator</option></select></label><button className="button button-primary" disabled={busy}>Create invitation</button>{invitation && <label>Invitation link<input readOnly value={invitation} onFocus={event => event.currentTarget.select()} /></label>}</form></>}
      </>}
    </section>
  </AppShell>;
}
