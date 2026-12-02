"use client";

import { createContext, ReactNode, useContext, useEffect, useState } from "react";
import desktopMessages from "@/lib/desktop-messages.json";

type Language = "en" | "hu" | "ar";
type Messages = Record<string, { hu: string; ar: string }>;
const messages: Messages = {
  ...desktopMessages,
  "My account": { hu: "Saját fiók", ar: "حسابي" },
  "Sign out": { hu: "Kijelentkezés", ar: "تسجيل الخروج" },
  "Use light theme": { hu: "Világos téma használata", ar: "استخدام المظهر الفاتح" },
  "Use dark theme": { hu: "Sötét téma használata", ar: "استخدام المظهر الداكن" },
  "Color theme": { hu: "Színtéma", ar: "مظهر الألوان" },
  "Administrator": { hu: "Rendszergazda", ar: "مسؤول النظام" },
  "Signing in": { hu: "Bejelentkezés folyamatban", ar: "جارٍ تسجيل الدخول" },
  "Use the account assigned by your organization administrator.": { hu: "Használja a szervezete rendszergazdája által hozzárendelt fiókot.", ar: "استخدم الحساب الذي خصصه لك مسؤول مؤسستك." },
  "Supabase authentication is not configured.": { hu: "A Supabase-hitelesítés nincs beállítva.", ar: "لم تتم تهيئة مصادقة Supabase." },
  "The email or password is incorrect.": { hu: "Az e-mail-cím vagy a jelszó helytelen.", ar: "البريد الإلكتروني أو كلمة المرور غير صحيحة." },
  "Unable to sign in right now. Please try again.": { hu: "Most nem sikerült bejelentkezni. Próbálja újra.", ar: "تعذر تسجيل الدخول الآن. يرجى المحاولة مرة أخرى." },
  "Main navigation": { hu: "Fő navigáció", ar: "التنقل الرئيسي" },
  "Open navigation": { hu: "Navigáció megnyitása", ar: "فتح قائمة التنقل" },
  "Close navigation": { hu: "Navigáció bezárása", ar: "إغلاق قائمة التنقل" },
  "Authenticated user": { hu: "Hitelesített felhasználó", ar: "مستخدم موثّق" },
  "Local development": { hu: "Helyi fejlesztés", ar: "تطوير محلي" },
  "Local operator": { hu: "Helyi kezelő", ar: "مشغّل محلي" },
  "Some content remains in English.": { hu: "Egyes tartalmak még angol nyelvűek.", ar: "لا يزال بعض المحتوى باللغة الإنجليزية." },
};
const LanguageContext = createContext<{
  language: Language; selectLanguage: (value: Language) => void; t: (value: string) => string;
} | null>(null);

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState<Language>("en");
  useEffect(() => {
    let stored: string | null = null;
    try { stored = sessionStorage.getItem("myhr-language"); } catch { /* Optional session preference. */ }
    if (stored === "hu" || stored === "ar") {
      const restored = stored;
      const frame = requestAnimationFrame(() => setLanguage(restored));
      return () => cancelAnimationFrame(frame);
    }
  }, []);
  useEffect(() => {
    document.documentElement.lang = language;
    document.documentElement.dir = language === "ar" ? "rtl" : "ltr";
  }, [language]);
  function selectLanguage(value: Language) {
    setLanguage(value);
    try { sessionStorage.setItem("myhr-language", value); } catch { /* Keep in-memory preference. */ }
  }
  const t = (value: string) => language === "en" ? value : messages[value]?.[language] ?? value;
  return <LanguageContext.Provider value={{ language, selectLanguage, t }}>{children}</LanguageContext.Provider>;
}

export function useLanguage() {
  const context = useContext(LanguageContext);
  if (!context) throw new Error("LanguageProvider is required");
  return context;
}

export function LanguageSelect() {
  const { language, selectLanguage, t } = useLanguage();
  return <div className="language-select"><label>{t("Language")}
    <select value={language} onChange={event => selectLanguage(event.target.value as Language)}>
      <option value="en" lang="en">English</option><option value="hu" lang="hu">Magyar</option><option value="ar" lang="ar">العربية</option>
    </select></label>{language !== "en" && <small>{t("Some content remains in English.")}</small>}</div>;
}
