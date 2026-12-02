"use client";
import { FormEvent, useEffect, useState } from "react";
import { ClipboardList, Eye, EyeOff, LoaderCircle, Lock, LogIn, Mail, Moon, Sun } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { getSupabaseBrowserClient, usesSupabaseAuth } from "@/lib/supabase";

export default function LoginPage() {
  const { ready, user } = useAuth();
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [theme, setTheme] = useState<"light" | "dark">("light");

  // Signing out of a dark workspace must return to the light login screen.
  useEffect(() => {
    document.documentElement.dataset.theme = "light";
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
    try {
      const { error: signInError } = await client.auth.signInWithPassword({
        email: String(data.get("email") ?? "").trim(),
        password: String(data.get("password") ?? ""),
      });
      if (signInError) {
        setError(signInError.code === "invalid_credentials"
          ? "The email or password is incorrect."
          : "Unable to sign in right now. Please try again.");
      }
    } catch {
      setError("Unable to sign in right now. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  if (!usesSupabaseAuth || (ready && user)) return null;

  return (
    <main className="login-page">
      <section className="login-panel login-panel-parity" aria-labelledby="login-title">
        <div className="login-theme theme-toggle" aria-label="Color theme">
          {([['light', Sun], ['dark', Moon]] as const).map(([value, Icon]) => (
            <button key={value} type="button" aria-label={`Use ${value} theme`} aria-pressed={theme === value}
              onClick={() => { setTheme(value); document.documentElement.dataset.theme = value; }}>
              <Icon size={16} />
            </button>
          ))}
        </div>
        <span className="login-mark login-mark-parity"><ClipboardList size={26} /></span>
        <p className="login-brand">MyHR.</p>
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
