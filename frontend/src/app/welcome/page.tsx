import type { Metadata } from "next";
import Link from "next/link";
import { Building2 } from "lucide-react";
import styles from "./welcome.module.css";

export const metadata: Metadata = {
  title: "MyHR",
  description: "MyHR employee management for the web and Windows.",
};

const defaultWindowsPreview = "https://github.com/ibrahimify/MyHR/releases/download/windows-preview-2026.12.01/MyHR-setup.exe";

// Render only an HTTPS URL without embedded credentials.
function windowsDownloadUrl(): string | null {
  const value = process.env.MYHR_WINDOWS_DOWNLOAD_URL ?? defaultWindowsPreview;
  if (!value) return null;
  try {
    const url = new URL(value);
    return url.protocol === "https:" && !url.username && !url.password
      ? url.href
      : null;
  } catch {
    return null;
  }
}

export default function WelcomePage() {
  const downloadUrl = windowsDownloadUrl();
  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <Link className={styles.brand} href="/welcome" aria-label="MyHR home">
          <span className={styles.mark}><Building2 size={19} aria-hidden="true" /></span>
          MyHR
        </Link>
        <Link className={styles.headerLink} href="/">Open workspace</Link>
      </header>
      <main className={styles.main}>
        <section className={styles.hero} aria-labelledby="welcome-title">
          <p className={styles.eyebrow}>Web &amp; Windows</p>
          <h1 id="welcome-title">MyHR</h1>
          <div className={styles.actions}>
            <Link className={styles.primary} href="/">Use web version</Link>
            {downloadUrl ? (
              <><a className={styles.secondary} href={downloadUrl}>Download for Windows</a>{downloadUrl === defaultWindowsPreview && <span className={styles.unavailable}>Unsigned preview</span>}</>
            ) : (
              <span className={styles.unavailable}>Windows download not yet available</span>
            )}
          </div>
        </section>
        <section className={styles.features} aria-label="MyHR capabilities">
          <article><h2>People &amp; structure</h2><p>Keep employee details, roles, and organizational units together.</p></article>
          <article><h2>HR workflows</h2><p>Manage recognition, progression, reporting, and bulk imports.</p></article>
          <article><h2>Accountability</h2><p>Review audit events and manage access within your organization.</p></article>
        </section>
      </main>
      <footer className={styles.footer}>
        <span>MyHR · Muhammad Ibrahim Shoeb</span>
        <div><a href="https://linkedin.com/in/ibrahimify">LinkedIn</a><a href="https://github.com/ibrahimify">GitHub</a></div>
      </footer>
    </div>
  );
}
