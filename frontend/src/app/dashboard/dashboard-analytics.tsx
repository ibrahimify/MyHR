"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { Calendar } from "lucide-react";
import { useLanguage } from "@/components/language-provider";
import { apiRequest } from "@/lib/api";
import { useModalFocus } from "@/lib/use-modal-focus";

type Period = "week" | "month" | "year" | "ytd" | "custom";
type Level = "division" | "department" | "unit" | "team";
type TrendBucket = { start: string; end_exclusive: string; count: number };
type Trend = { buckets: TrendBucket[] };
type Distribution = { items: { name: string; count: number }[] };

const ORG_LEVELS: { key: Level; label: string; title: string }[] = [
  { key: "division", label: "Division", title: "Employees by Division" },
  { key: "department", label: "Department", title: "Employees by Department" },
  { key: "unit", label: "Unit", title: "Employees by Unit" },
  { key: "team", label: "Team", title: "Employees by Team" },
];

const TREND_PERIODS: { key: Period; label: string }[] = [
  { key: "week", label: "Week" },
  { key: "month", label: "Month" },
  { key: "year", label: "Year" },
  { key: "ytd", label: "YTD" },
  { key: "custom", label: "Custom" },
];

export function smoothLinePath(points: { x: number; y: number }[]) {
  if (!points.length) return "";
  if (points.length === 1) return `M ${points[0].x} ${points[0].y}`;
  let d = `M ${points[0].x.toFixed(2)} ${points[0].y.toFixed(2)}`;
  for (let i = 1; i < points.length; i++) {
    const prev = points[i - 1];
    const curr = points[i];
    const dx = (curr.x - prev.x) * 0.45;
    d += ` C ${(prev.x + dx).toFixed(2)} ${prev.y.toFixed(2)}, ${(curr.x - dx).toFixed(2)} ${curr.y.toFixed(2)}, ${curr.x.toFixed(2)} ${curr.y.toFixed(2)}`;
  }
  return d;
}

export function formatBucketLabel(startIso: string, period: string) {
  const date = new Date(`${startIso}T00:00:00Z`);
  if (Number.isNaN(date.getTime())) return startIso;
  if (period === "week" || period === "month") {
    return date.toLocaleDateString("en-US", { month: "short", day: "2-digit", timeZone: "UTC" });
  }
  return date.toLocaleDateString("en-US", { month: "short", timeZone: "UTC" });
}

export function DashboardAnalytics() {
  return (
    <div className="dashboard-grid dashboard-primary-charts">
      <OrganizationDistribution />
      <PromotionTrend />
    </div>
  );
}

function OrganizationDistribution() {
  const { t } = useLanguage();
  const [level, setLevel] = useState<Level>("division");
  const [data, setData] = useState<Distribution | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [hover, setHover] = useState<{ name: string; count: number; idx: number } | null>(null);
  const sequence = useRef(0);

  const load = useCallback(async () => {
    const id = ++sequence.current;
    setLoading(true);
    setError("");
    try {
      const result = await apiRequest<Distribution>(`/api/dashboard/organization-distribution?level=${level}`);
      if (id === sequence.current) setData(result);
    } catch (reason) {
      if (id === sequence.current) {
        setData(null);
        setError(reason instanceof Error ? reason.message : "Distribution could not be loaded.");
      }
    } finally {
      if (id === sequence.current) setLoading(false);
    }
  }, [level]);

  useEffect(() => {
    const timer = window.setTimeout(() => void load(), 0);
    const requests = sequence;
    return () => {
      window.clearTimeout(timer);
      requests.current++;
    };
  }, [load]);

  const activeMeta = ORG_LEVELS.find((item) => item.key === level) ?? ORG_LEVELS[0];
  const items = data?.items ?? [];
  const max = Math.max(1, ...items.map((row) => row.count));

  return (
    <section className="dashboard-panel dashboard-distribution" aria-labelledby="distribution-title">
      <div className="dashboard-panel-heading">
        <h2 id="distribution-title">{t(activeMeta.title)}</h2>
        <div className="pill-filter-group" role="group" aria-label={t("Organization level")}>
          {ORG_LEVELS.map((item) => (
            <button
              key={item.key}
              type="button"
              className={`pill-filter${level === item.key ? " active" : ""}`}
              aria-pressed={level === item.key}
              onClick={() => {
                if (item.key === level) return;
                sequence.current++;
                setData(null);
                setLoading(true);
                setLevel(item.key);
              }}
            >
              {t(item.label)}
            </button>
          ))}
        </div>
      </div>

      {loading && <p className="chart-status" role="status">{t("Loading distribution...")}</p>}
      {error && (
        <p className="chart-status" role="alert">
          {t(error)}{" "}
          <button className="button button-secondary" type="button" onClick={() => void load()}>{t("Retry")}</button>
        </p>
      )}
      {!loading && data && (
        items.length ? (
          <div className="hbar-chart-wrap" onMouseLeave={() => setHover(null)}>
            <div className="hbar-grid" aria-hidden="true">
              <span style={{ left: "25%" }} />
              <span style={{ left: "50%" }} />
              <span style={{ left: "75%" }} />
            </div>
            <div className="hbar-rows">
              {items.map((row, idx) => {
                const pct = Math.max(2.5, (row.count / max) * 100);
                return (
                  <div
                    key={`${row.name}-${idx}`}
                    className="hbar-row"
                    onMouseEnter={() => setHover({ name: row.name, count: row.count, idx })}
                  >
                    <span className="hbar-label" title={row.name}>{row.name}</span>
                    <div className="hbar-track">
                      <span className="hbar-fill" style={{ width: `${pct}%` }} />
                      <b className="hbar-value">{row.count}</b>
                    </div>
                  </div>
                );
              })}
            </div>
            <div className="hbar-origin" aria-hidden="true">0</div>
            {hover && (
              <div className="chart-tooltip" style={{ top: `${Math.min(82, hover.idx * 8 + 6)}%` }}>
                <strong>{hover.name}</strong>
                <span>{t("Employees")}: <b>{hover.count}</b></span>
              </div>
            )}
          </div>
        ) : (
          <p className="chart-empty">{t("No active employees to display.")}</p>
        )
      )}
    </section>
  );
}

function PromotionTrend() {
  const { t } = useLanguage();
  const [period, setPeriod] = useState<Period>("ytd");
  const [customOpen, setCustomOpen] = useState(false);
  const [customStart, setCustomStart] = useState(() => {
    const d = new Date();
    d.setMonth(d.getMonth() - 1);
    return d.toISOString().slice(0, 10);
  });
  const [customEnd, setCustomEnd] = useState(() => new Date().toISOString().slice(0, 10));
  const [customError, setCustomError] = useState("");
  const [query, setQuery] = useState("period=ytd");
  const [data, setData] = useState<Trend | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [hoverIndex, setHoverIndex] = useState<number | null>(null);
  const sequence = useRef(0);

  const load = useCallback(async () => {
    const id = ++sequence.current;
    setLoading(true);
    setError("");
    try {
      const result = await apiRequest<Trend>(`/api/dashboard/promotion-trend?${query}`);
      if (id === sequence.current) setData(result);
    } catch (reason) {
      if (id === sequence.current) {
        setData(null);
        setError(reason instanceof Error ? reason.message : "Promotion trend could not be loaded.");
      }
    } finally {
      if (id === sequence.current) setLoading(false);
    }
  }, [query]);

  useEffect(() => {
    const timer = window.setTimeout(() => void load(), 0);
    const requests = sequence;
    return () => {
      window.clearTimeout(timer);
      requests.current++;
    };
  }, [load]);

  function selectPeriod(next: Period) {
    if (next === "custom") {
      setCustomError("");
      setCustomOpen(true);
      return;
    }
    setPeriod(next);
    sequence.current++;
    setData(null);
    setLoading(true);
    setQuery(`period=${next}`);
  }

  function applyCustom(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!customStart || !customEnd || customStart > customEnd) {
      setCustomError(t("Invalid date range."));
      return;
    }
    setCustomOpen(false);
    setPeriod("custom");
    sequence.current++;
    setData(null);
    setLoading(true);
    setQuery(`period=custom&start=${customStart}&end=${customEnd}`);
  }

  const buckets = data?.buckets ?? [];
  const max = Math.max(1, ...buckets.map((row) => row.count));
  const mid = Math.floor(max / 2);
  const yTicks = Array.from(new Set([0, mid, max])).sort((a, b) => a - b);

  const left = 42;
  const right = 588;
  const top = 16;
  const bottom = 178;
  const width = right - left;
  const height = bottom - top;

  const coords = buckets.map((row, index) => ({
    x: buckets.length === 1 ? left + width / 2 : left + (index * width) / (buckets.length - 1),
    y: bottom - (row.count / max) * height,
  }));
  const lineD = smoothLinePath(coords);
  const areaD = coords.length > 1
    ? `${lineD} L ${coords[coords.length - 1].x.toFixed(2)} ${bottom} L ${coords[0].x.toFixed(2)} ${bottom} Z`
    : "";

  return (
    <section className="dashboard-panel dashboard-promotion-trend" aria-labelledby="promotion-trend-title">
      <div className="dashboard-panel-heading">
        <h2 id="promotion-trend-title">{t("Promotion trend")}</h2>
        <div className="pill-filter-group" role="group" aria-label={t("Trend period")}>
          {TREND_PERIODS.map((item) => (
            <button
              key={item.key}
              type="button"
              className={`pill-filter${period === item.key ? " active" : ""}`}
              aria-pressed={period === item.key}
              onClick={() => selectPeriod(item.key)}
            >
              {t(item.label)}
            </button>
          ))}
        </div>
      </div>

      {loading && <p className="chart-status" role="status">{t("Loading promotion trend...")}</p>}
      {error && (
        <p className="chart-status" role="alert">
          {t(error)}{" "}
          <button className="button button-secondary" type="button" onClick={() => void load()}>{t("Retry")}</button>
        </p>
      )}
      {!loading && data && (
        <div className="line-chart-box" onMouseLeave={() => setHoverIndex(null)}>
          <svg
            className="desktop-line-svg promotion-line-chart"
            viewBox="0 0 600 212"
            role="img"
            aria-label={t("Promotion counts")}
          >
            <defs>
              <linearGradient id="promoAreaGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="var(--chart-promotion)" stopOpacity="0.16" />
                <stop offset="100%" stopColor="var(--chart-promotion)" stopOpacity="0" />
              </linearGradient>
            </defs>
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

            {yTicks.map((val) => {
              const y = bottom - (val / max) * height;
              return (
                <text key={val} x={left - 8} y={y + 4} textAnchor="end" className="chart-y-label">
                  {val}
                </text>
              );
            })}

            {hoverIndex !== null && coords[hoverIndex] && (
              <line
                x1={coords[hoverIndex].x}
                x2={coords[hoverIndex].x}
                y1={top}
                y2={bottom}
                className="chart-hover-rule"
              />
            )}

            {areaD && <path d={areaD} fill="url(#promoAreaGrad)" />}
            {lineD && <path d={lineD} fill="none" stroke="var(--chart-promotion)" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round" />}

            {coords.map((point, index) => (
              <g key={buckets[index].start}>
                <circle
                  cx={point.x}
                  cy={point.y}
                  r={hoverIndex === index ? 5.2 : 4.3}
                  className="chart-hollow-dot"
                  stroke="var(--chart-promotion)"
                />
                <circle
                  cx={point.x}
                  cy={point.y}
                  r={14}
                  fill="transparent"
                  onMouseEnter={() => setHoverIndex(index)}
                />
              </g>
            ))}

            {buckets.map((row, index) => {
              if (buckets.length > 8 && index % 2 !== 0) return null;
              return (
                <text
                  key={`x-${row.start}`}
                  x={coords[index].x}
                  y={bottom + 20}
                  textAnchor="middle"
                  className="chart-x-label"
                >
                  {formatBucketLabel(row.start, period)}
                </text>
              );
            })}
          </svg>
          {hoverIndex !== null && buckets[hoverIndex] && (
            <div
              className="chart-tooltip"
              style={{
                left: `${Math.min(72, Math.max(8, (coords[hoverIndex].x / 600) * 100))}%`,
                top: "12px",
              }}
            >
              <strong>{formatBucketLabel(buckets[hoverIndex].start, period)}</strong>
              <span>{t("Promotions")}: <b>{buckets[hoverIndex].count}</b></span>
            </div>
          )}
        </div>
      )}

      {customOpen && (
        <CustomRangeDialog onClose={() => setCustomOpen(false)}>
            <header className="custom-range-header">
              <span className="custom-range-icon"><Calendar size={18} /></span>
              <div>
                <h2 id="custom-range-title">{t("Custom Date Range")}</h2>
                <p>{t("Choose the exact date window for the promotion trend chart.")}</p>
              </div>
            </header>
            <form onSubmit={applyCustom} className="custom-range-form">
              {customError && <p className="form-alert" role="alert">{customError}</p>}
              <label>
                <span>{t("Start date")}</span>
                <input type="date" value={customStart} onChange={(e) => setCustomStart(e.target.value)} required />
              </label>
              <label>
                <span>{t("End date")}</span>
                <input type="date" value={customEnd} onChange={(e) => setCustomEnd(e.target.value)} required />
              </label>
              <div className="custom-range-actions">
                <button type="button" className="button button-secondary" onClick={() => setCustomOpen(false)}>{t("Cancel")}</button>
                <button type="submit" className="button button-primary">{t("Apply")}</button>
              </div>
            </form>
        </CustomRangeDialog>
      )}
    </section>
  );
}

function CustomRangeDialog({ onClose, children }: { onClose: () => void; children: React.ReactNode }) {
  const dialogRef = useRef<HTMLElement>(null);
  useModalFocus(dialogRef, dialogRef, onClose);
  return <div className="dialog-backdrop" onMouseDown={event => event.target === event.currentTarget && onClose()}>
    <section ref={dialogRef} tabIndex={-1} className="form-dialog custom-range-dialog" role="dialog" aria-modal="true" aria-labelledby="custom-range-title">{children}</section>
  </div>;
}
