"use client";
import { FormEvent, useEffect, useState } from "react";
import { LanguageSelect, useLanguage } from "@/components/language-provider";
import Link from "next/link";
import { useAuth } from "@/components/auth-provider";
import { getSupabaseBrowserClient } from "@/lib/supabase";
import { apiRequest } from "@/lib/api";

const pendingInvitationKey = "myhr-pending-invitation";
function invitationFragment(value: string) {
  return /^#(?:platform\.)?[^.\s]+\.[^.\s]+$/.test(value);
}

export default function AcceptInvitation() {
  const { t } = useLanguage();
  const { ready, user } = useAuth();
  const [error, setError] = useState(""); const [message, setMessage] = useState(""); const [busy, setBusy] = useState(false);
  const [creating, setCreating] = useState(false);
  useEffect(() => {
    if (!ready) return;
    try {
      const current = window.location.hash;
      if (invitationFragment(current)) sessionStorage.setItem(pendingInvitationKey, current);
      else if (!current) {
        const saved = sessionStorage.getItem(pendingInvitationKey);
        if (saved && invitationFragment(saved)) window.history.replaceState(null, "", `${window.location.pathname}${window.location.search}${saved}`);
      }
    } catch { /* The original invitation link remains usable when storage is disabled. */ }
  }, [ready, user?.id]);
  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); const data = new FormData(event.currentTarget); const client = getSupabaseBrowserClient();
    if (!client) { setError("Hosted authentication is required."); return; }
    setBusy(true); setError(""); setMessage("");
    try {
      const credentials = { email: String(data.get("email")), password: String(data.get("password")) };
      const { data: result, error: failure } = creating ? await client.auth.signUp({ ...credentials, options: { emailRedirectTo: `${window.location.origin}/accept-invitation` } }) : await client.auth.signInWithPassword(credentials);
      if (failure) setError(creating ? "Account creation failed. Check the authentication policy or sign in." : "Sign-in failed. Check your credentials.");
      else if (creating && !result.session) setMessage("If confirmation is required, check your email, then reopen the invitation link and sign in.");
    } catch { setError("Authentication is unavailable. Try again."); }
    finally { setBusy(false); }
  }
  async function switchAccount() {
    const client = getSupabaseBrowserClient();
    if (!client) { setError("Hosted authentication is required."); return; }
    setBusy(true); setError("");
    try {
      const { error: failure } = await client.auth.signOut({ scope: 'local' });
      if (failure) setError("Sign-out failed. Try again.");
    } catch { setError("Authentication is unavailable. Try again."); }
    finally { setBusy(false); }
  }
  async function accept() {
    const parts = window.location.hash.slice(1).split(".");
    const platform = parts[0] === "platform";
    const [id, token] = platform ? parts.slice(1) : parts;
    if (!id || !token || parts.length !== (platform ? 3 : 2)) { setError("The invitation link is incomplete."); return; }
    setBusy(true); setError("");
    try { await apiRequest(`/api/${platform ? "platform" : "settings"}/invitations/${encodeURIComponent(id)}/accept`, { method: "POST", body: JSON.stringify({ token }) }); window.history.replaceState(null, "", window.location.pathname); try { sessionStorage.removeItem(pendingInvitationKey); } catch { /* Optional session storage. */ } setMessage("Invitation accepted. You can now open your workspace."); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Invitation could not be accepted."); }
    finally { setBusy(false); }
  }
  return <main className="login-page"><section className="login-panel"><LanguageSelect /><h1>{t("Join an organization")}</h1><p>{t("Sign in with the verified email address specified in your invitation.")}</p>{error && <p role="alert">{t(error)}</p>}{message && <p role="status">{t(message)}{message.startsWith("Invitation accepted") && <> <Link href="/">{t("Open workspace")}</Link></>}</p>}{ready && !user && <form onSubmit={signIn}><label className="field">{t("Email")}<input name="email" type="email" dir="ltr" required /></label><label className="field">{t("Password")}<input name="password" type="password" dir="ltr" minLength={8} required /></label><button className="button button-primary" disabled={busy}>{t(creating ? "Create account" : "Sign in")}</button><button type="button" className="button button-secondary" disabled={busy} onClick={() => { setCreating(!creating); setError(""); setMessage(""); }}>{t(creating ? "I already have an account" : "Create a sign-in account")}</button></form>}{ready && user && !message && <><button className="button button-primary" disabled={busy} onClick={() => void accept()}>{t("Accept invitation")}</button><button type="button" className="button button-secondary" disabled={busy} onClick={() => void switchAccount()}>{t("Sign in with another account")}</button></>}</section></main>;
}
