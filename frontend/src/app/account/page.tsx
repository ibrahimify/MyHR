"use client";
import { FormEvent, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { RequireAuth } from "@/components/auth-provider";
import { getSupabaseBrowserClient, usesSupabaseAuth } from "@/lib/supabase";

export default function AccountPage() { return <RequireAuth><Account /></RequireAuth>; }
function Account() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (busy) return;
    const form = event.currentTarget; const data = new FormData(form);
    const password = String(data.get("password") || "");
    if (password !== data.get("confirm")) { setError("New passwords do not match."); return; }
    const client = getSupabaseBrowserClient();
    if (!client) { setError("Password management requires hosted authentication."); return; }
    setBusy(true); setError(""); setMessage("");
    try {
      const { error: failure } = await client.auth.updateUser({ current_password: String(data.get("current") || ""), password });
      if (failure) { setError("Password could not be changed. Check your current password and the authentication policy."); return; }
      form.reset(); setMessage("Password changed.");
    } catch { setError("Password could not be changed. Try again."); }
    finally { setBusy(false); }
  }
  return <AppShell activePath="/account"><header className="page-header"><div><p className="breadcrumb">System / My account</p><h1>My account</h1><p>Change your sign-in password.</p></div></header>
    {error && <p role="alert">{error}</p>}{message && <p role="status">{message}</p>}
    {usesSupabaseAuth ? <form className="recognition-history recognition-form" onSubmit={save}>
      <label>Current password<input name="current" type="password" autoComplete="current-password" required /></label>
      <label>New password<input name="password" type="password" autoComplete="new-password" minLength={8} required /></label>
      <label>Confirm new password<input name="confirm" type="password" autoComplete="new-password" minLength={8} required /></label>
      <button className="button button-primary" disabled={busy}>Change password</button>
    </form> : <p>Password management is available with hosted authentication.</p>}
  </AppShell>;
}
