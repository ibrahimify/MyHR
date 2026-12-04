"use client";
import { useLanguage } from "@/components/language-provider";
import { EmployeeRace } from "@/lib/employees";
import "./parity-visuals.css";

export function EmployeeRaceVisual({ race }: { race: EmployeeRace }) {
  const { t, language } = useLanguage();
  const date = (value: string | null | undefined) => value ? new Date(value).toLocaleDateString(language) : "—";
  const progress = Math.max(0, Math.min(100, race.progress_pct ?? 0));
  return <div className="employee-race-visual">
    <div className="race-title-track"><b>{race.current_title ?? "—"}</b><span aria-hidden="true">→</span><b>{race.next_title ?? "—"}</b></div>
    <progress aria-label={t("Promotion progress")} max={100} value={progress} />
    <dl className="race-dates"><div><dt>{t("Started")}</dt><dd>{date(race.race_start)}</dd></div><div><dt>{t("Expected")}</dt><dd>{date(race.expected_promotion_date)}</dd></div></dl>
    {!!race.steps?.length && <><h4>{t("Sub-race milestones")}</h4><ol className="race-milestones">{race.steps.map((step, index) => <li key={`${step.label}-${index}`} data-completed={step.completed}>
      <span className="milestone-dot" aria-hidden="true">{step.completed ? "✓" : index + 1}</span><div><b>{step.label}</b><small>{date(step.due_date)} · {step.increment}</small><small>{t(step.completed ? "Completed" : "Upcoming")}</small></div>
    </li>)}</ol></>}
  </div>;
}
