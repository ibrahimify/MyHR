"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Award, Check, CheckCheck, Coins, TrendingUp, TriangleAlert, Upload, UserPlus, UsersRound } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { EmployeeForm } from "@/components/employee-form";
import "./dashboard-parity.css";
import { RequireAuth, useAuth } from "@/components/auth-provider";
import { useLanguage } from "@/components/language-provider";
import { apiRequest } from "@/lib/api";
import { DashboardAnalytics, formatBucketLabel, smoothLinePath } from "./dashboard-analytics";
import { useModalFocus } from "@/lib/use-modal-focus";

type Comparison = { current: number; previous: number; delta: string };
type PriorityData = {
  promotion_pipeline?: { eligible_now: number; due_three: number; due_six: number };
  increment_queue?: { due_now: number; next_30: number; next_60: number; next_90: number };
  attention_signals?: { active_sanctions: number; sanction_delay_months: number; other_track: number };
};
type UpcomingItem = {
  name: string;
  current_title: string;
  next_title?: string;
  months_remaining: number;
  eligible?: boolean;
  progress_pct?: number;
};
type Dashboard = PriorityData & {
  comparative_ytd?: { employees: Comparison; commendations: Comparison; sanctions: Comparison };
  total_employees: number;
  active_employees: number;
  active_sanctions: number;
  commendations_this_year: number;
  eligible_promotions: number;
  increments_due: number;
  departments: { name: string; count: number }[];
  upcoming: UpcomingItem[];
  recent_activity: { action: string; description: string; actor: string | null; date: string }[];
};
type IncrementQuote = {
  employee_id: number;
  employee_ref: string;
  name: string;
  salary_before: number;
  salary_after: number;
  currency: string;
  increment_type?: string;
  increment_value?: number;
  revision: string;
};

export default function DashboardPage() {
  return (
    <RequireAuth>
      <DashboardWorkspace />
    </RequireAuth>
  );
}

function DashboardWorkspace() {
  const { t } = useLanguage();
  const { user } = useAuth();
  const identity = user?.id ?? "local";
  const [roleState, setRoleState] = useState<{ identity: string; role: string } | null>(null);
  const [creating, setCreating] = useState(false);
  const [reviewOpen, setReviewOpen] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    void apiRequest<{ role: string }>("/api/session", { signal: controller.signal, cache: "no-store" })
      .then((value) => { if (!controller.signal.aborted) setRoleState({ identity, role: value.role }); })
      .catch(() => { if (!controller.signal.aborted) setRoleState(null); });
    return () => controller.abort();
  }, [identity]);

  const isAdmin = roleState?.identity === identity && roleState.role === "admin";
  const [data, setData] = useState<Dashboard | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const sequence = useRef(0);

  const load = useCallback(async () => {
    const id = ++sequence.current;
    setLoading(true);
    setError("");
    try {
      const result = await apiRequest<Dashboard>("/api/dashboard");
      if (id === sequence.current) setData(result);
    } catch (reason) {
      if (id === sequence.current) setError(reason instanceof Error ? reason.message : "Dashboard could not be loaded.");
    } finally {
      if (id === sequence.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => void load(), 0);
    const requests = sequence;
    return () => {
      window.clearTimeout(timer);
      requests.current++;
    };
  }, [load]);

  return (
    <AppShell activePath="/dashboard">
      <div className="dashboard-workspace">
        <header className="dashboard-header">
          <h1>{t("Dashboard")}</h1>
          <p>{t("Welcome back! Here's what's happening with your organization.")}</p>
        </header>

        <div className="dashboard-shortcuts">
          <button className="button button-primary" type="button" onClick={() => setCreating(true)}>
            <UserPlus size={16} />
            {t("Add employee")}
          </button>
          {isAdmin && (
            <Link className="button button-secondary" href="/imports">
              <Upload size={16} />
              {t("Import data")}
            </Link>
          )}
        </div>

        {error && (
          <p className="form-alert" role="alert">
            {t(error)}{" "}
            <button className="button button-secondary" type="button" onClick={() => void load()}>{t("Retry")}</button>
          </p>
        )}
        {loading && !data && <p role="status">{t("Loading dashboard...")}</p>}

        {data && (
          <>
            {data.increments_due > 0 && (
              <section className="dashboard-increments" aria-label={t("Salary increments")}>
                <span className="increment-alert-icon" aria-hidden="true"><Coins size={15} /></span>
                <div className="increment-alert-copy">
                  <strong>{t("Salary Increments Due")}</strong>
                  <span>{t("{count} employee(s) are due for annual salary increment.", { count: data.increments_due })}</span>
                </div>
                <button className="button button-secondary" type="button" onClick={() => setReviewOpen(true)}>
                  {t("Review")}
                </button>
              </section>
            )}

            <section className="dashboard-metrics" aria-label={t("Workforce overview")}>
              <Metric
                tone="headcount"
                icon={<UsersRound size={21} />}
                value={data.total_employees}
                label="Total Employees"
                detail={data.comparative_ytd ? t("{delta} new YTD", { delta: data.comparative_ytd.employees.delta }) : t("{count} active", { count: data.active_employees })}
                positive={!data.comparative_ytd?.employees.delta.startsWith("-")}
              />
              <Metric
                tone="promotion"
                icon={<TrendingUp size={21} />}
                value={data.eligible_promotions}
                label="Pending Promotions"
                detail={t("+{count} eligible now", { count: data.eligible_promotions })}
                positive
              />
              <Metric
                tone="commendation"
                icon={<Award size={21} />}
                value={data.commendations_this_year}
                label="Commendations"
                detail={data.comparative_ytd ? t("{delta} vs previous YTD", { delta: data.comparative_ytd.commendations.delta }) : t("Issued this calendar year")}
                positive={!data.comparative_ytd?.commendations.delta.startsWith("-")}
              />
              <Metric
                tone="sanction"
                icon={<TriangleAlert size={21} />}
                value={data.active_sanctions}
                label="Active Sanctions"
                detail={data.comparative_ytd ? t("{delta} issued vs previous YTD", { delta: data.comparative_ytd.sanctions.delta }) : t("Open disciplinary actions")}
                positive={!data.comparative_ytd?.sanctions.delta.startsWith("-")}
              />
            </section>

            <DashboardAnalytics />

            <div className="dashboard-grid dashboard-insights">
              <TimelinePanel />
              <PrioritySignals data={data} />
            </div>

            <div className="dashboard-grid dashboard-bottom-grid">
              <section className="dashboard-panel dashboard-activity-card">
                <div className="dashboard-panel-heading">
                  <h2>{t("Recent activity")}</h2>
                  {isAdmin && <Link className="panel-view-link" href="/audit">{t("View All")}</Link>}
                </div>
                {data.recent_activity.length ? (
                  <div className="activity-feed">
                    {data.recent_activity.slice(0, 5).map((row, index) => (
                      <div className="activity-row" key={`${row.date}-${index}`}>
                        <span className="activity-dot" aria-hidden="true" />
                        <div className="activity-body">
                          <strong>{formatActionName(row.action)}</strong>
                          <span>{row.description || t("Organization record updated")}</span>
                          <small>{t("by {user}", { user: row.actor || t("System") })}</small>
                        </div>
                        <time>{formatShortDateTime(row.date)}</time>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="chart-empty">{t("No activity recorded yet.")}</p>
                )}
              </section>

              <section className="dashboard-panel dashboard-upcoming-card">
                <div className="dashboard-panel-heading">
                  <h2>{t("Upcoming Promotions")}</h2>
                  <Link className="panel-view-link" href="/promotions">{t("View All")}</Link>
                </div>
                {data.upcoming.length ? (
                  <div className="upcoming-list">
                    {data.upcoming.slice(0, 3).map((row, index) => {
                      const eligible = row.eligible ?? row.months_remaining === 0;
                      const pct = row.progress_pct ?? (eligible ? 100 : Math.max(0, Math.min(99, Math.round(((12 - row.months_remaining) / 12) * 100))));
                      return (
                        <div className="promo-mini-card" key={`${row.name}-${index}`}>
                          <div className="promo-mini-top">
                            <div>
                              <strong>{row.name}</strong>
                              <span>{row.next_title ? `${row.current_title} to ${row.next_title}` : row.current_title}</span>
                            </div>
                            <em className={`promo-mini-badge ${eligible ? "eligible" : "progress"}`}>
                              {eligible ? t("Eligible") : t("{count} mo", { count: row.months_remaining })}
                            </em>
                          </div>
                          <div className="promo-mini-bar">
                            <span className={eligible ? "eligible" : "progress"} style={{ width: `${pct}%` }} />
                          </div>
                          <small>{t("{percent}% complete", { percent: pct })}</small>
                        </div>
                      );
                    })}
                  </div>
                ) : (
                  <p className="chart-empty">{t("No upcoming progression records.")}</p>
                )}
              </section>
            </div>
          </>
        )}

        {creating && (
          <EmployeeForm
            employee={null}
            onClose={() => setCreating(false)}
            onSaved={() => {
              setCreating(false);
              void load();
            }}
          />
        )}

        {reviewOpen && (
          <SalaryIncrementReviewDialog
            onClose={() => setReviewOpen(false)}
            onChanged={() => void load()}
          />
        )}
      </div>
    </AppShell>
  );
}

function formatActionName(action: string) {
  return (action || "Activity")
    .replaceAll(".", " ")
    .replaceAll("_", " ")
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

function formatShortDateTime(iso: string) {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso.slice(0, 10);
  const mon = date.toLocaleDateString("en-US", { month: "short", day: "2-digit", timeZone: "UTC" });
  const hm = iso.slice(11, 16);
  return hm ? `${mon}, ${hm}` : mon;
}

function Metric({
  tone,
  icon,
  value,
  label,
  detail,
  positive,
}: {
  tone: "headcount" | "promotion" | "commendation" | "sanction";
  icon: React.ReactNode;
  value: number;
  label: string;
  detail: string;
  positive: boolean;
}) {
  const { t } = useLanguage();
  return (
    <div className="dashboard-metric">
      <div className="metric-copy">
        <small className="metric-label">{t(label)}</small>
        <b>{value}</b>
        <small className={`metric-delta ${positive ? "positive" : "negative"}`}>{detail}</small>
      </div>
      <span className={`metric-icon-box tone-${tone}`}>{icon}</span>
    </div>
  );
}

function PrioritySignals({ data }: { data: PriorityData }) {
  const { t } = useLanguage();
  if (!data.promotion_pipeline || !data.increment_queue || !data.attention_signals) return null;
  const pipeline = data.promotion_pipeline;
  const queue = data.increment_queue;
  const max = Math.max(1, ...Object.values(queue));

  return (
    <section className="dashboard-panel dashboard-priority" aria-labelledby="priority-signals-title">
      <h2 id="priority-signals-title">{t("Priority signals")}</h2>
      <section className="priority-block" aria-label={t("Promotion pipeline")}>
        <h3>{t("Promotion pipeline")}</h3>
        <div className="priority-metrics">
          {[
            { label: "Eligible now", count: pipeline.eligible_now, tone: "promotion" },
            { label: "Next 3 mo", count: pipeline.due_three, tone: "increment" },
            { label: "4-6 mo", count: pipeline.due_six, tone: "neutral" },
          ].map((item) => (
            <div key={item.label} className={`tone-${item.tone}`}>
              <b>{item.count}</b>
              <small>{t(item.label)}</small>
            </div>
          ))}
        </div>
      </section>

      <section className="priority-block" aria-label={t("Salary increment queue")}>
        <h3>{t("Salary increment queue")}</h3>
        <div className="queue-bars">
          {[
            { label: "Due now", count: queue.due_now },
            { label: "Next 30 days", count: queue.next_30 },
            { label: "Next 60 days", count: queue.next_60 },
            { label: "Next 90 days", count: queue.next_90 },
          ].map((item) => (
            <div key={item.label} className="queue-row">
              <span>{t(item.label)}</span>
              <i><span style={{ width: `${(item.count / max) * 100}%` }} /></i>
              <b>{item.count}</b>
            </div>
          ))}
        </div>
      </section>

      <div className="attention-list">
        {[
          { label: "Active sanctions", detail: "Open disciplinary actions", value: data.attention_signals.active_sanctions, href: "/sanctions?tab=active", tone: "sanction" },
          { label: "Sanction delay months", detail: "Total months added to promotion races", value: data.attention_signals.sanction_delay_months, href: "/sanctions?tab=active", tone: "sanction" },
          { label: "Other track", detail: "Employees outside the configured promotion tracks", value: data.attention_signals.other_track, href: "/", tone: "neutral" },
        ].map((sig) => (
          <div className="attention-row" key={sig.label}>
            <span className={`attention-dot tone-${sig.tone}`} aria-hidden="true" />
            <div className="attention-copy">
              <strong>{t(sig.label)}</strong>
              <small>{t(sig.detail)}</small>
            </div>
            <b className={`attention-val tone-${sig.tone}`}>{sig.value}</b>
            <Link className="button button-ghost" href={sig.href}>{t("View")}</Link>
          </div>
        ))}
      </div>
    </section>
  );
}

type Period = "week" | "month" | "year" | "ytd";
type SingleMeasure = "headcount" | "promotions" | "increments";
type Measure = SingleMeasure | "all";
type Bucket = { start: string; end_exclusive: string; headcount: number; promotions: number; increments: number };

const TIMELINE_PERIODS: { key: Period; label: string }[] = [
  { key: "week", label: "Week" },
  { key: "month", label: "Month" },
  { key: "year", label: "Year" },
  { key: "ytd", label: "YTD" },
];

const TIMELINE_METRICS: { key: Measure; label: string }[] = [
  { key: "headcount", label: "Headcount" },
  { key: "promotions", label: "Promotions" },
  { key: "increments", label: "Increments" },
  { key: "all", label: "All" },
];

const SERIES_META: Record<SingleMeasure, { label: string; colorVar: string }> = {
  headcount: { label: "Headcount", colorVar: "var(--chart-headcount)" },
  promotions: { label: "Promotions", colorVar: "var(--chart-promotion)" },
  increments: { label: "Increments", colorVar: "var(--chart-increment)" },
};

function TimelinePanel() {
  const { t } = useLanguage();
  const [period, setPeriod] = useState<Period>("ytd");
  const [measure, setMeasure] = useState<Measure>("all");
  const [buckets, setBuckets] = useState<Bucket[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [hoverIndex, setHoverIndex] = useState<number | null>(null);
  const sequence = useRef(0);

  const load = useCallback(async () => {
    const id = ++sequence.current;
    setLoading(true);
    setError("");
    try {
      const result = await apiRequest<{ buckets: Bucket[] }>(`/api/dashboard/timeline?period=${period}`);
      if (id === sequence.current) setBuckets(result.buckets);
    } catch (reason) {
      if (id === sequence.current) setError(reason instanceof Error ? reason.message : "Timeline could not be loaded.");
    } finally {
      if (id === sequence.current) setLoading(false);
    }
  }, [period]);

  useEffect(() => {
    const timer = window.setTimeout(() => void load(), 0);
    const requests = sequence;
    return () => {
      window.clearTimeout(timer);
      requests.current++;
    };
  }, [load]);

  const rows = buckets ?? [];
  const measures: SingleMeasure[] = measure === "all" ? ["headcount", "promotions", "increments"] : [measure];
  const indexed = measure === "all";
  const singleMax = Math.max(1, ...rows.map((r) => (measure === "all" ? 0 : r[measure])));

  const left = 48;
  const right = 622;
  const top = 16;
  const bottom = 188;
  const width = right - left;
  const height = bottom - top;

  const seriesData = measures.map((key) => {
    const peak = indexed ? Math.max(1, ...rows.map((r) => r[key])) : singleMax;
    const pts = rows.map((row, idx) => {
      const val = indexed ? (row[key] / peak) * 100 : row[key];
      const maxVal = indexed ? 100 : singleMax;
      return {
        x: rows.length === 1 ? left + width / 2 : left + (idx * width) / (rows.length - 1),
        y: bottom - (val / maxVal) * height,
      };
    });
    const pathD = smoothLinePath(pts);
    const showArea = (!indexed || key === "promotions") && pts.length > 1;
    const areaD = showArea ? `${pathD} L ${pts[pts.length - 1].x.toFixed(2)} ${bottom} L ${pts[0].x.toFixed(2)} ${bottom} Z` : "";
    return { key, pts, pathD, areaD };
  });

  const yLabels = indexed
    ? [0, 50, 100].map((v) => ({ v, label: `${v}%`, y: bottom - (v / 100) * height }))
    : Array.from(new Set([0, Math.floor(singleMax / 2), singleMax]))
        .sort((a, b) => a - b)
        .map((v) => ({ v, label: String(v), y: bottom - (v / singleMax) * height }));

  return (
    <section className="dashboard-panel dashboard-timeline" aria-labelledby="timeline-title">
      <div className="dashboard-panel-heading">
        <h2 id="timeline-title">{t("Workforce timeline")}</h2>
        <div className="pill-filter-group" role="group" aria-label={t("Period")}>
          {TIMELINE_PERIODS.map((item) => (
            <button
              key={item.key}
              type="button"
              className={`pill-filter${period === item.key ? " active" : ""}`}
              aria-pressed={period === item.key}
              onClick={() => {
                if (item.key === period) return;
                sequence.current++;
                setBuckets(null);
                setLoading(true);
                setPeriod(item.key);
              }}
            >
              {t(item.label)}
            </button>
          ))}
        </div>
      </div>

      <div className="timeline-metric-pills" role="group" aria-label={t("Measure")}>
        {TIMELINE_METRICS.map((item) => (
          <button
            key={item.key}
            type="button"
            className={`pill-filter${measure === item.key ? " active" : ""}`}
            aria-pressed={measure === item.key}
            onClick={() => setMeasure(item.key)}
          >
            {t(item.label)}
          </button>
        ))}
      </div>

      {loading && <p className="chart-status" role="status">{t("Loading timeline...")}</p>}
      {error && (
        <p className="chart-status" role="alert">
          {t(error)}{" "}
          <button className="button button-secondary" type="button" onClick={() => void load()}>{t("Retry")}</button>
        </p>
      )}
      {!loading && !error && buckets && (
        <div className="line-chart-box" onMouseLeave={() => setHoverIndex(null)}>
          <svg
            className="desktop-line-svg timeline-chart"
            viewBox="0 0 640 226"
            role="img"
            aria-label={t("Workforce timeline")}
          >
            {[0.25, 0.5, 0.75].map((ratio) => (
              <line
                key={ratio}
                x1={left}
                x2={right}
                y1={top + height * ratio}
                y2={top + height * ratio}
                className="chart-grid-line"
              />
            ))}
            <line x1={left} y1={bottom} x2={right} y2={bottom} className="chart-axis-line" />
            <line x1={left} y1={bottom} x2={left} y2={top} className="chart-axis-line" />

            {yLabels.map((item) => (
              <text key={item.v} x={left - 8} y={item.y + 4} textAnchor="end" className="chart-y-label">
                {item.label}
              </text>
            ))}

            {hoverIndex !== null && seriesData[0]?.pts[hoverIndex] && (
              <line
                x1={seriesData[0].pts[hoverIndex].x}
                x2={seriesData[0].pts[hoverIndex].x}
                y1={top}
                y2={bottom}
                className="chart-hover-rule"
              />
            )}

            {seriesData.map((s) => (
              <g key={s.key}>
                {s.areaD && <path d={s.areaD} fill={SERIES_META[s.key].colorVar} fillOpacity="0.09" />}
                {s.pathD && <path d={s.pathD} fill="none" stroke={SERIES_META[s.key].colorVar} strokeWidth="2.15" strokeLinecap="round" strokeLinejoin="round" />}
                {s.pts.map((pt, idx) => (
                  <circle
                    key={`${s.key}-${idx}`}
                    cx={pt.x}
                    cy={pt.y}
                    r={hoverIndex === idx ? 4.4 : 3.4}
                    className="chart-hollow-dot"
                    stroke={SERIES_META[s.key].colorVar}
                  />
                ))}
              </g>
            ))}

            {rows.map((row, idx) => {
              if (rows.length > 10 && idx % 2 !== 0) return null;
              const pt = seriesData[0]?.pts[idx];
              if (!pt) return null;
              return (
                <text key={`tx-${row.start}`} x={pt.x} y={bottom + 20} textAnchor="middle" className="chart-x-label">
                  {formatBucketLabel(row.start, period)}
                </text>
              );
            })}

            {rows.map((_, idx) => {
              const pt = seriesData[0]?.pts[idx];
              if (!pt) return null;
              const colW = width / Math.max(rows.length, 1);
              return (
                <rect
                  key={`hit-${idx}`}
                  x={pt.x - colW / 2}
                  y={top}
                  width={colW}
                  height={height}
                  fill="transparent"
                  onMouseEnter={() => setHoverIndex(idx)}
                />
              );
            })}
          </svg>

          <div className="timeline-legend">
            {measures.map((key) => (
              <span key={key}>
                <i style={{ background: SERIES_META[key].colorVar }} />
                {t(SERIES_META[key].label)}
              </span>
            ))}
          </div>

          {hoverIndex !== null && rows[hoverIndex] && (
            <div
              className="chart-tooltip"
              style={{
                left: `${Math.min(70, Math.max(8, ((seriesData[0]?.pts[hoverIndex]?.x ?? 200) / 640) * 100))}%`,
                top: "12px",
              }}
            >
              <strong>{formatBucketLabel(rows[hoverIndex].start, period)}</strong>
              {measures.map((key) => (
                <span key={key}>
                  {t(SERIES_META[key].label)}: <b>{rows[hoverIndex][key]}</b>
                </span>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}

function SalaryIncrementReviewDialog({ onClose, onChanged }: { onClose: () => void; onChanged: () => void }) {
  const { t } = useLanguage();
  const [rows, setRows] = useState<IncrementQuote[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [approvedIds, setApprovedIds] = useState<number[]>([]);
  const [busy, setBusy] = useState(false);
  const dialogRef = useRef<HTMLElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);
  useModalFocus(dialogRef, closeRef, onClose, busy);

  useEffect(() => {
    const controller = new AbortController();
    apiRequest<{ increments: IncrementQuote[] }>("/api/progression", { signal: controller.signal })
      .then((res) => { if (!controller.signal.aborted) setRows(res.increments); })
      .catch((err) => { if (!controller.signal.aborted) setError(err instanceof Error ? err.message : "Failed to load increments."); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, []);

  async function approveOne(quote: IncrementQuote) {
    if (busy || approvedIds.includes(quote.employee_id)) return;
    setBusy(true);
    setError("");
    try {
      await apiRequest(`/api/progression/increment/${quote.employee_id}/approve`, {
        method: "POST",
        body: JSON.stringify({ revision: quote.revision, notes: "" }),
      });
      setApprovedIds((prev) => [...prev, quote.employee_id]);
      onChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approval failed.");
    } finally {
      setBusy(false);
    }
  }

  async function approveAll() {
    const pending = rows.filter((r) => !approvedIds.includes(r.employee_id));
    if (busy || !pending.length) return;
    setBusy(true);
    setError("");
    try {
      for (let offset = 0; offset < pending.length; offset += 200) {
        const res = await apiRequest<{ items: { employee_id: number; success: boolean; error?: string }[] }>(
          "/api/progression/increments/approve-batch",
          {
            method: "POST",
            body: JSON.stringify({
              items: pending.slice(offset, offset + 200).map((r) => ({ employee_id: r.employee_id, revision: r.revision })),
            }),
          },
        );
        const okIds = res.items.filter((x) => x.success).map((x) => x.employee_id);
        if (okIds.length) {
          setApprovedIds((prev) => [...new Set([...prev, ...okIds])]);
          onChanged();
        }
        const errs = res.items.filter((x) => !x.success).map((x) => x.error).filter(Boolean);
        if (errs.length) {
          setError(errs.join(" "));
          break;
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Batch approval failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="dialog-backdrop" onMouseDown={(e) => e.target === e.currentTarget && !busy && onClose()}>
      <section ref={dialogRef} className="form-dialog increment-review-dialog" role="dialog" aria-modal="true" aria-labelledby="inc-review-title">
        <header className="increment-dialog-header">
          <h2 id="inc-review-title">{t("Annual Salary Increment Review")}</h2>
          <p>{t("{count} employee(s) are due for annual salary increment.", { count: rows.length })}</p>
        </header>
        {error && <p className="form-alert" role="alert">{error}</p>}
        <div className="increment-dialog-body">
          {loading ? (
            <p role="status">{t("Loading...")}</p>
          ) : (
            <table className="desktop-table">
              <thead>
                <tr>
                  <th>{t("Employee")}</th>
                  <th>{t("Current Salary")}</th>
                  <th>{t("New Salary")}</th>
                  <th>{t("Increment")}</th>
                  <th>{t("Action")}</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => {
                  const approved = approvedIds.includes(row.employee_id);
                  const incText = row.increment_type === "fixed"
                    ? `+${row.currency} ${(row.increment_value ?? 0).toFixed(2)}`
                    : `+${row.increment_value ?? 0}%`;
                  return (
                    <tr key={row.employee_id}>
                      <td>{row.name} ({row.employee_ref})</td>
                      <td>{row.currency} {row.salary_before.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</td>
                      <td>{row.currency} {row.salary_after.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</td>
                      <td className="inc-positive">{incText}</td>
                      <td>
                        {approved ? (
                          <span className="approved-pill">{t("Approved")}</span>
                        ) : (
                          <button type="button" className="button button-success-outline" disabled={busy} onClick={() => void approveOne(row)}>
                            <Check size={13} />
                            {t("Approve")}
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>
        <footer className="increment-dialog-footer">
          <button type="button" className="button button-primary" disabled={busy || loading || rows.every((r) => approvedIds.includes(r.employee_id))} onClick={() => void approveAll()}>
            <CheckCheck size={16} />
            {t("Approve All")}
          </button>
          <button ref={closeRef} type="button" className="button button-secondary" disabled={busy} onClick={onClose}>
            {t("Close")}
          </button>
        </footer>
      </section>
    </div>
  );
}
