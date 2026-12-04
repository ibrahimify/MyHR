"use client";

import { ReactNode, useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  Award,
  Building2,
  ClipboardList,
  CloudUpload,
  LayoutDashboard,
  LogOut,
  Menu,
  Network,
  Settings,
  TrendingUp,
  TriangleAlert,
  UsersRound,
  X,
} from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { ThemeToggle } from "@/components/theme-toggle";
import { LanguageSelect, useLanguage } from "@/components/language-provider";
import { apiRequest } from "@/lib/api";

const navigationGroups = [
  {
    label: "Overview",
    items: [{ label: "Dashboard", icon: LayoutDashboard, href: "/dashboard" }],
  },
  {
    label: "People",
    items: [
      { label: "Employees", icon: UsersRound, href: "/" },
      { label: "Org hierarchy", icon: Network, href: "/org-hierarchy" },
    ],
  },
  {
    label: "Growth",
    items: [
      { label: "Promotions", icon: TrendingUp, href: "/promotions" },
      { label: "Commendations", icon: Award, href: "/commendations" },
    ],
  },
  {
    label: "Compliance",
    items: [
      { label: "Sanctions", icon: TriangleAlert, href: "/sanctions" },
      { label: "Audit log", icon: ClipboardList, href: "/audit", adminOnly: true },
    ],
  },
  {
    label: "Data",
    items: [{ label: "Import data", icon: CloudUpload, href: "/imports", adminOnly: true }],
  },
  {
    label: "System",
    items: [
      { label: "Settings", icon: Settings, href: "/settings", adminOnly: true },
    ],
  },
];

export function AppShell({
  activePath,
  children,
}: {
  activePath: "/" | "/org-hierarchy" | "/titles" | "/commendations" | "/sanctions" | "/promotions" | "/dashboard" | "/reports" | "/audit" | "/imports" | "/settings" | "/account" | "/anomaly-review";
  children: ReactNode;
}) {
  const { user, signOut } = useAuth();
  const { t } = useLanguage();
  const [branding, setBranding] = useState({ name: "MyHR", subtitle: "Employee Management" });
  const identity = user?.id ?? "local";
  const [sessionRole, setSessionRole] = useState<{ identity: string; role: string } | null>(null);
  const [sessionFailure, setSessionFailure] = useState<string | null>(null);
  const [sessionAttempt, setSessionAttempt] = useState(0);
  const role = sessionRole?.identity === identity ? sessionRole.role : null;
  const [navigationOpen, setNavigationOpen] = useState(false);
  const mobileMenuButtonRef = useRef<HTMLButtonElement>(null);
  const sidebarBodyRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const controller = new AbortController();
    const refresh = () => { void apiRequest<{ name: string; subtitle: string }>("/api/settings/branding", { signal: controller.signal }).then(value => { if (!controller.signal.aborted) setBranding(value); }).catch(() => {}); };
    refresh(); window.addEventListener("myhr-branding-changed", refresh);
    return () => { controller.abort(); window.removeEventListener("myhr-branding-changed", refresh); };
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void apiRequest<{ organization_id: number; role: string }>("/api/session", { signal: controller.signal, cache: "no-store" })
      .then((value) => {
        if (!controller.signal.aborted) {
          setSessionRole({ identity, role: value.role });
          setSessionFailure(null);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setSessionRole(null);
          setSessionFailure(identity);
        }
      });
    return () => { controller.abort(); };
  }, [identity, sessionAttempt]);

  useEffect(() => {
    if (!navigationOpen) return;
    const trigger = mobileMenuButtonRef.current;
    const drawer = sidebarBodyRef.current;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        setNavigationOpen(false);
        return;
      }
      if (event.key !== "Tab" || !drawer || !trigger) return;
      const drawerControls = Array.from(
        drawer.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ),
      );
      const controls = [trigger, ...drawerControls];
      const first = controls[0];
      const last = controls[controls.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }

    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.body.style.overflow = previousOverflow;
      document.removeEventListener("keydown", handleKeyDown);
      trigger?.focus();
    };
  }, [navigationOpen]);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-heading">
          <Link className="brand" href="/dashboard" aria-label="MyHR dashboard">
            <span className="brand-mark"><Building2 size={22} /></span>
            <span className="brand-copy"><b>{branding.name}</b><small>{t(branding.subtitle)}</small></span>
          </Link>
          <button
            className="mobile-menu-button"
            ref={mobileMenuButtonRef}
            onClick={() => setNavigationOpen((open) => !open)}
            aria-controls="mobile-navigation"
            aria-expanded={navigationOpen}
            aria-label={t(navigationOpen ? "Close navigation" : "Open navigation")}
            type="button"
          >
            {navigationOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
        <div
          className={`sidebar-body ${navigationOpen ? "open" : ""}`}
          id="mobile-navigation"
          ref={sidebarBodyRef}
        >
          <nav aria-label={t("Main navigation")}>
            {navigationGroups.map((group) => {
              const items = group.items.filter((item) => !("adminOnly" in item && item.adminOnly) || role === "admin");
              if (items.length === 0) return null;
              return (
              <div className="nav-group" key={group.label}>
                <div className="nav-section-heading"><span>{t(group.label)}</span><i /></div>
                {items.map((item) => {
                  const Icon = item.icon;
                  return "href" in item && item.href ? (
                    <Link
                      className={`nav-item ${activePath === item.href ? "active" : ""}`}
                      href={item.href}
                      key={item.label}
                      onClick={() => setNavigationOpen(false)}
                      aria-current={activePath === item.href ? "page" : undefined}
                    >
                      <Icon size={18} /><span>{t(item.label)}</span>
                    </Link>
                  ) : (
                    <button
                      className="nav-item"
                      disabled
                      key={item.label}
                      title={`${item.label} is not yet available on the web`}
                      type="button"
                    >
                      <Icon size={18} /><span>{t(item.label)}</span>
                    </button>
                  );
                })}
              </div>
              );
            })}
          </nav>
          <div className="sidebar-footer">
            {sessionFailure === identity && <div role="alert">
              <p>{t("Navigation permissions could not be loaded.")}</p>
              <button className="button button-secondary" type="button" onClick={() => setSessionAttempt(value => value + 1)}>{t("Retry")}</button>
            </div>}
            <div className="identity-card">
              <span className="avatar"><UsersRound size={15} /></span>
              <span>
                <b>{user?.email?.split("@")[0] ?? (role === "admin" ? "System Administrator" : t("HR Officer"))}</b>
                <small>{user ? (role === "admin" ? "admin" : t("HR Officer")) : (role === "admin" ? "admin" : t("HR Officer"))}</small>
              </span>
            </div>
            <ThemeToggle />
            <LanguageSelect compact />
            {user && (
              <button className="logout-button" onClick={() => void signOut()} type="button">
                <LogOut size={17} />{t("Logout")}
              </button>
            )}
          </div>
        </div>
      </aside>
      <main
        aria-hidden={navigationOpen ? true : undefined}
        className="workspace"
        id="main"
        inert={navigationOpen ? true : undefined}
      >
        {children}
      </main>
    </div>
  );
}
