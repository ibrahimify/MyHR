"use client";

import { Moon, Sun } from "lucide-react";
import { useEffect, useState } from "react";
import { useLanguage } from "@/components/language-provider";

type Theme = "light" | "dark";

function initialTheme(): Theme {
  if (typeof window === "undefined") return "light";
  try {
    const saved = window.localStorage.getItem("myhr-theme");
    if (saved === "light" || saved === "dark") return saved;
  } catch { /* The toggle still works when browser storage is unavailable. */ }
  return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

export function ThemeToggle() {
  const { t } = useLanguage();
  const [theme, setTheme] = useState<Theme>("light");

  useEffect(() => {
    const selected = initialTheme();
    document.documentElement.dataset.theme = selected;
    const frame = window.requestAnimationFrame(() => setTheme(selected));
    return () => window.cancelAnimationFrame(frame);
  }, []);

  function selectTheme(nextTheme: Theme) {
    setTheme(nextTheme);
    document.documentElement.dataset.theme = nextTheme;
    try { window.localStorage.setItem("myhr-theme", nextTheme); } catch { /* Session-only fallback. */ }
  }

  return (
    <div className="theme-toggle" aria-label={t("Color theme")}>
      <button
        aria-label={t("Use light theme")}
        aria-pressed={theme === "light"}
        onClick={() => selectTheme("light")}
        title="Light theme"
        type="button"
      >
        <Sun size={16} />
      </button>
      <button
        aria-label={t("Use dark theme")}
        aria-pressed={theme === "dark"}
        onClick={() => selectTheme("dark")}
        title="Dark theme"
        type="button"
      >
        <Moon size={16} />
      </button>
    </div>
  );
}
