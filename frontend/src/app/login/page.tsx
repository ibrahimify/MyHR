"use client";
import { FormEvent, useEffect, useState } from "react";
import { ClipboardList, Eye, EyeOff, LoaderCircle, Lock, LogIn, Mail } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { getSupabaseBrowserClient, usesSupabaseAuth } from "@/lib/supabase";

export default function LoginPage() {
  const { ready, user } = useAuth();
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  // The login screen always presents in light mode, even after signing out of a
  // dark workspace. Force light while this page is mounted without overwriting
  // the stored workspace preference, then restore it on unmount so the workspace
  // theme is unchanged. The theme toggle itself lives in the workspace shell,
  // owned by the shared theme component, and is intentionally absent here.
  useEffect(() => {
    const root = document.documentElement;
    const previous = root.dataset.theme;
    root.dataset.theme = "light";
    return () => {
      const stored = window.localStorage.getItem("myhr-theme");
      root.dataset.theme = stored === "dark" ? "dark" : previous ?? "light";
    };
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setError("");
    const data = new FormData(event.currentTarget);
    const client = getSupabaseBrowserClient();
    if (!client) {
      setError("Supabase authentication is not configured.");
      setSubmitting(false);
      return;
    }
    const { error: signInError } = await client.auth.signInWithPassword({
      email: String(data.get("email") ?? "").trim(),
      password: String(data.get("password") ?? ""),
    });
    if (signInError) {
      setError("The email or password is incorrect.");
      setSubmitting(false);
    }
  }

  if (!usesSupabaseAuth || (ready && user)) return null;

  return (
    <main className="login-page">
      <section className="login-panel login-panel-parity" aria-labelledby="login-title">
        <span className="login-mark login-mark-parity"><ClipboardList size={26} /></span>
        <p className="eyebrow">MyHR workspace</p>
        <h1 id="login-title">Sign in</h1>
        <p>Use the account assigned by your organization administrator.</p>
        <form onSubmit={submit}>
          {error && <div className="form-alert" role="alert">{error}</div>}
          <label className="field login-field">
            <span>Email</span>
            <span className="login-input">
              <Mail aria-hidden className="login-input-icon" size={18} />
              <input name="email" type="email" autoComplete="email" placeholder="you@organization.example" required />
            </span>
          </label>
          <label className="field login-field">
            <span>Password</span>
            <span className="login-input">
              <Lock aria-hidden className="login-input-icon" size={18} />
              <input
                name="password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                placeholder="Enter your password"
                required
              />
              <button
                type="button"
                className="login-password-toggle"
                aria-label={showPassword ? "Hide password" : "Show password"}
                aria-pressed={showPassword}
                title={showPassword ? "Hide password" : "Show password"}
                onClick={() => setShowPassword((value) => !value)}
              >
                {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </span>
          </label>
          <button className="button button-primary" disabled={submitting} type="submit">
            {submitting ? <LoaderCircle className="spin" size={17} /> : <LogIn size={17} />}
            {submitting ? "Signing in" : "Sign in"}
          </button>
        </form>
        <hr className="login-separator" />
        <p className="login-footer">Authorized personnel only</p>
        <div className="login-roles" aria-hidden>
          <span className="login-role"><i className="login-role-dot login-role-admin" />Administrator</span>
          <span className="login-role"><i className="login-role-dot login-role-hr" />HR Officer</span>
        </div>
      </section>
    </main>
  );
}
