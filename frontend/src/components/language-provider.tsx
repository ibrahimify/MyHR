"use client";

import { createContext, ReactNode, useContext, useEffect, useState } from "react";
import dashboardMessages from "@/lib/dashboard-messages.json";
import parityMessages from "@/lib/parity-messages.json";
import employeeStartingTitleMessages from "@/lib/employee-starting-title-messages.json";
import employeeDeleteMessages from "@/lib/employee-delete-messages.json";
import progressionHistoryMessages from "@/lib/progression-history-messages.json";
import directoryFilterMessages from "@/lib/directory-filter-messages.json";
import employeeFieldsMessages from "@/lib/employee-fields-messages.json";
import demoMessages from "@/lib/demo-messages.json";
import platformMessages from "@/lib/platform-messages.json";
import importsMessages from "@/lib/imports-messages.json";
import auditMessages from "@/lib/audit-messages.json";
import hierarchyMessages from "@/lib/hierarchy-messages.json";
import trackMessages from "@/lib/track-messages.json";
import reportsMessages from "@/lib/reports-messages.json";
import settingsMessages from "@/lib/settings-messages.json";
import recognitionMessages from "@/lib/recognition-messages.json";
import accountMessages from "@/lib/account-messages.json";
import desktopMessages from "@/lib/desktop-messages.json";

import promotionsPageMessages from "@/lib/promotions-page-messages.json";
import titlesMessages from "@/lib/titles-messages.json";
import rulesMessages from "@/lib/rules-messages.json";
import directoryMessages from "@/lib/directory-messages.json";
import employeeReviewMessages from "@/lib/employee-review-messages.json";

type Language = "en" | "hu" | "ar";
type Messages = Record<string, { hu: string; ar: string }>;
const messages: Messages = {
  "Navigation permissions could not be loaded.": { hu: "A navigációs jogosultságok nem tölthetők be.", ar: "تعذر تحميل أذونات التنقل." },
  ...desktopMessages,
  ...dashboardMessages,
  ...parityMessages,
  ...employeeStartingTitleMessages,
  ...employeeDeleteMessages,
  ...progressionHistoryMessages,
  ...directoryFilterMessages,
  ...accountMessages,
  ...settingsMessages,
  ...reportsMessages,
  ...hierarchyMessages,
  ...auditMessages,
  ...platformMessages,
  ...demoMessages,
  ...employeeFieldsMessages,
  ...importsMessages,
  ...trackMessages,
  ...recognitionMessages,
  ...directoryMessages,
  ...promotionsPageMessages,
  ...rulesMessages,
  ...titlesMessages,
  ...employeeReviewMessages,
  "Reports": { hu: "Jelentések", ar: "التقارير" },
  "My account": { hu: "Saját fiók", ar: "حسابي" },
  "Sign out": { hu: "Kijelentkezés", ar: "تسجيل الخروج" },
  "Logout": { hu: "Kijelentkezés", ar: "تسجيل الخروج" },
  "Employee Management": { hu: "Munkavállalói nyilvántartás", ar: "إدارة الموظفين" },
  "Username": { hu: "Felhasználónév", ar: "اسم المستخدم" },
  "Enter your username": { hu: "Adja meg a felhasználónevet", ar: "أدخل اسم المستخدم" },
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
  "Employee profile": { hu: "Munkavállalói profil", ar: "ملف الموظف" },
  "Performance": { hu: "Teljesítmény", ar: "الأداء" },
  "Organization unit": { hu: "Szervezeti egység", ar: "الوحدة التنظيمية" },
  "Manager": { hu: "Vezető", ar: "المدير" },
  "Work contact": { hu: "Munkahelyi elérhetőség", ar: "بيانات الاتصال بالعمل" },
  "No work email": { hu: "Nincs munkahelyi e-mail-cím", ar: "لا يوجد بريد إلكتروني للعمل" },
  "No work phone": { hu: "Nincs munkahelyi telefonszám", ar: "لا يوجد هاتف للعمل" },
  "Not recorded": { hu: "Nincs rögzítve", ar: "غير مسجّل" },
  "Not assigned": { hu: "Nincs hozzárendelve", ar: "غير معيّن" },
  "Not on a promotion track": { hu: "Nincs előléptetési útvonalon", ar: "ليس ضمن مسار ترقية" },
  "{count} months remaining": { hu: "{count} hónap van hátra", ar: "الأشهر المتبقية: {count}" },
  "{count} months": { hu: "{count} hónap", ar: "عدد الأشهر: {count}" },
  "Title #{id}": { hu: "Beosztás #{id}", ar: "المسمى الوظيفي رقم {id}" },
  "Unit #{id}": { hu: "Egység #{id}", ar: "الوحدة رقم {id}" },
  "Employee #{id}": { hu: "Munkavállaló #{id}", ar: "الموظف رقم {id}" },
};
const LanguageContext = createContext<{
  language: Language; selectLanguage: (value: Language) => void; t: (value: string, parameters?: Record<string, string | number>) => string;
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
  const t = (value: string, parameters: Record<string, string | number> = {}) => {
    const translated = language === "en" ? value : messages[value]?.[language] ?? value;
    return translated.replace(/\{([^{}]+)\}/g, (placeholder, key: string) =>
      Object.hasOwn(parameters, key) ? String(parameters[key]) : placeholder);
  };
  return <LanguageContext.Provider value={{ language, selectLanguage, t }}>{children}</LanguageContext.Provider>;
}

export function useLanguage() {
  const context = useContext(LanguageContext);
  if (!context) throw new Error("LanguageProvider is required");
  return context;
}

export function LanguageSelect({ compact = false }: { compact?: boolean }) {
  const { language, selectLanguage, t } = useLanguage();
  return <div className={`language-select${compact ? " language-select-compact" : ""}`}><label><span>{t("Language")}</span>
    <select aria-label={t("Language")} value={language} onChange={event => selectLanguage(event.target.value as Language)}>
      <option value="en" lang="en">English</option><option value="hu" lang="hu">Magyar</option><option value="ar" lang="ar">العربية</option>
    </select></label>{!compact && language !== "en" && <small>{t("Some content remains in English.")}</small>}</div>;
}
