"use client";
import { FormEvent, useState } from "react";
import { useLanguage } from "@/components/language-provider";
import { AppShell } from "@/components/app-shell";
import { RequireAuth } from "@/components/auth-provider";
import { getSupabaseBrowserClient, usesSupabaseAuth } from "@/lib/supabase";

export default function AccountPage() { return <RequireAuth><Account /></RequireAuth>; }
function Account() {
  const { t } = useLanguage();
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
  return <AppShell activePath="/account"><header className="page-header"><div><p className="breadcrumb">{t("System / My account")}</p><h1>{t("My account")}</h1><p>{t("Change your sign-in password.")}</p></div></header>
    {error && <p role="alert">{t(error)}</p>}{message && <p role="status">{t(message)}</p>}
    {usesSupabaseAuth ? <form className="recognition-history recognition-form" onSubmit={save}>
      <label>{t("Current password")}<input name="current" type="password" dir="ltr" autoComplete="current-password" required /></label>
      <label>{t("New password")}<input name="password" type="password" dir="ltr" autoComplete="new-password" minLength={8} required /></label>
      <label>{t("Confirm new password")}<input name="confirm" type="password" dir="ltr" autoComplete="new-password" minLength={8} required /></label>
      <button className="button button-primary" disabled={busy}>{t("Change password")}</button>
    </form> : <p>{t("Password management is available with hosted authentication.")}</p>}
  </AppShell>;
}
