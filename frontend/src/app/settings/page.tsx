"use client";
import { FormEvent, useEffect, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { RequireAuth } from "@/components/auth-provider";
import { apiRequest } from "@/lib/api";

type Settings = { name: string; subtitle: string; address: string; fiscal_start: string; timezone: string; revision: number };
type User = { id: number; username: string; full_name: string; role: "admin" | "hr_officer"; is_active: boolean; linked: boolean; revision: string };
export default function SettingsPage() { return <RequireAuth><Workspace /></RequireAuth>; }
function Workspace() {
  const [settings, setSettings] = useState<Settings | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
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
    try { setSettings(await apiRequest<Settings>("/api/settings", { method: "PUT", body: JSON.stringify(settings) })); setMessage("Organization settings saved."); }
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
  return <AppShell activePath="/settings"><header className="page-header"><div><p className="breadcrumb">System / Settings</p><h1>Organization settings</h1><p>Manage your organization and its linked accounts.</p></div></header>
    {error && <p role="alert">{error}</p>}{message && <p role="status">{message}</p>}
    {settings && <><form className="recognition-history recognition-form" onSubmit={save}><h2>Organization information</h2>
      {([["name", "Organization name"], ["subtitle", "Subtitle"], ["address", "Address"], ["fiscal_start", "Fiscal year start (MM-DD)"], ["timezone", "Timezone"]] as const).map(([key, label]) => <label key={key}>{label}<input required={key !== "address"} value={settings[key]} onChange={event => setSettings({ ...settings, [key]: event.target.value })} /></label>)}
      <button className="button button-primary" disabled={busy}>Save organization settings</button></form>
      <section className="recognition-history"><h2>Users</h2><p>Sign-in accounts are managed through Supabase Auth. This page manages existing linked profiles.</p>
      <div className="report-table"><div><table><thead><tr><th>User</th><th>Role</th><th>Status</th><th>Action</th></tr></thead><tbody>{users.map(user => <tr key={user.id}><td>{user.full_name}<br /><small>{user.username}</small></td><td><select aria-label={`Role for ${user.username}`} value={user.role} disabled={busy} onChange={event => void update(user, { role: event.target.value as User["role"] })}><option value="admin">Administrator</option><option value="hr_officer">HR officer</option></select></td><td>{user.is_active ? "Active" : "Inactive"}{!user.linked && " · Not linked"}</td><td><button className="button button-secondary" disabled={busy} onClick={() => void update(user, { is_active: !user.is_active })}>{user.is_active ? "Deactivate" : "Reactivate"}</button></td></tr>)}</tbody></table></div></div></section></>}
  </AppShell>;
}
