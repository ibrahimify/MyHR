"use client";
import { FormEvent, useEffect, useState } from "react";
import { ClipboardList, Eye, EyeOff, Globe, LoaderCircle, Lock, Moon, Sun, User } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { getSupabaseBrowserClient, usesSupabaseAuth } from "@/lib/supabase";
import { LanguageSelect, useLanguage } from "@/components/language-provider";

const DOT_POSITIONS = Array.from({ length: 49 }, (_, idx) => ({
  cx: 12 + (idx % 7) * 14,
  cy: 12 + Math.floor(idx / 7) * 14,
}));

export default function LoginPage() {
  const { ready, user } = useAuth();
  const { t } = useLanguage();
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const demoUsernames = Boolean(process.env.NEXT_PUBLIC_DEMO_ADMIN_EMAIL || process.env.NEXT_PUBLIC_DEMO_HR_EMAIL);

  // The login screen always presents in light mode, and persisting it keeps the
  // workspace consistent after sign-in instead of reverting to a stored theme.
  useEffect(() => {
    document.documentElement.dataset.theme = "light";
    try { window.localStorage.setItem("myhr-theme", "light"); } catch { /* storage unavailable */ }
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
      const identifier = String(data.get("email") ?? "").trim();
      const aliases: Record<string, string | undefined> = {
        admin: process.env.NEXT_PUBLIC_DEMO_ADMIN_EMAIL,
        hr_officer: process.env.NEXT_PUBLIC_DEMO_HR_EMAIL,
      };
      const email = identifier.includes("@") ? identifier : aliases[identifier.toLowerCase()];
      if (!email) { setError("The email or password is incorrect."); return; }
      const { error: signInError } = await client.auth.signInWithPassword({
        email,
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
      <svg className="login-backdrop" viewBox="0 0 1440 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
        <circle className="login-blob" cx="55" cy="65" r="135" />
        <circle className="login-blob" cx="1380" cy="840" r="160" />
        <g className="login-dots" transform="translate(1008, 234)">
          {DOT_POSITIONS.map((dot, idx) => (
            <circle key={idx} cx={dot.cx} cy={dot.cy} r="1.4" />
          ))}
        </g>
        {Array.from({ length: 13 }, (_, i) => (
          <ellipse key={`tl-${i}`} className="login-arc" cx={140 + i * 25} cy={215 + i * 11} rx={260 + i * 9} ry={180 + i * 6} />
        ))}
        {Array.from({ length: 10 }, (_, i) => (
          <ellipse key={`br-${i}`} className="login-arc" cx={1240 - i * 23} cy={760 - i * 14} rx={230 + i * 9} ry={170 + i * 6} />
        ))}
      </svg>
      <section className="login-panel login-panel-parity" aria-labelledby="login-title">
        <div className="login-card-tools">
          <div className="login-theme theme-toggle" aria-label={t("Color theme")}>
            {([['light', Sun], ['dark', Moon]] as const).map(([value, Icon]) => (
              <button key={value} type="button" aria-label={t(`Use ${value} theme`)} aria-pressed={theme === value}
                onClick={() => { setTheme(value); document.documentElement.dataset.theme = value; try { window.localStorage.setItem("myhr-theme", value); } catch { /* storage unavailable */ } }}>
                <Icon size={16} />
              </button>
            ))}
          </div>
        </div>
        <span className="login-mark login-mark-parity"><ClipboardList size={34} /></span>
        <h1 id="login-title" className="login-brand">MyHR</h1>
        <p className="login-subtitle">{t("Employee Management")}</p>
        <div className="login-language-wrap">
          <div className="login-language-heading">
            <Globe size={16} aria-hidden="true" />
            <span>{t("Language")}</span>
          </div>
          <LanguageSelect compact />
        </div>
        <form onSubmit={submit}>
          {error && <div className="form-alert" role="alert">{t(error)}</div>}
          <label className="field login-field">
            <span>{t(demoUsernames ? "Email or username" : "Username")}</span>
            <span className="login-input">
              <User aria-hidden className="login-input-icon" size={18} />
              <input name="email" type={demoUsernames ? "text" : "email"} dir="ltr" autoComplete="username" placeholder={demoUsernames ? "admin / hr_officer" : t("Enter your username")} required />
            </span>
          </label>
          <label className="field login-field">
            <span>{t("Password")}</span>
            <span className="login-input">
              <Lock aria-hidden className="login-input-icon" size={18} />
              <input
                name="password"
                dir="ltr"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                placeholder={t("Enter your password")}
                required
              />
              <button
                type="button"
                className="login-password-toggle"
                aria-label={t(showPassword ? "Hide password" : "Show password")}
                aria-pressed={showPassword}
                title={t(showPassword ? "Hide password" : "Show password")}
                onClick={() => setShowPassword((value) => !value)}
              >
                {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </span>
          </label>
          <button className="button button-primary login-submit-btn" disabled={submitting} type="submit">
            {submitting && <LoaderCircle className="spin" size={17} />}
            {t(submitting ? "Signing in" : "Sign in")}
          </button>
        </form>
        <hr className="login-separator" />
        <p className="login-footer">{t("Authorized personnel only")}</p>
        <div className="login-roles" aria-hidden>
          <span className="login-role"><i className="login-role-dot login-role-admin" />{t("Administrator")}</span>
          <span className="login-role"><i className="login-role-dot login-role-hr" />{t("HR Officer")}</span>
        </div>
      </section>
    </main>
  );
}
