"use client";

import { useLanguage } from "@/components/language-provider";

import { FormEvent, useRef, useState } from "react";
import { BriefcaseBusiness, X } from "lucide-react";
import { ApiError } from "@/lib/api";
import {
  createTitle,
  DegreeRequirement,
  IncrementType,
  JobTitle,
  JobTitleInput,
  updateTitle,
} from "@/lib/titles";
import { useModalFocus } from "@/lib/use-modal-focus";

export function TitleForm({
  title,
  titles,
  onClose,
  onSaved,
}: {
  title?: JobTitle;
  titles: JobTitle[];
  onClose: () => void;
  onSaved: (title: JobTitle, created: boolean) => void;
}) {
  const { t } = useLanguage();
  const [name, setName] = useState(title?.name ?? "");
  const [label, setLabel] = useState(title?.label ?? "");
  const [degree, setDegree] = useState<DegreeRequirement>(title?.degree_requirement ?? "any");
  const [salaryMin, setSalaryMin] = useState(String(title?.base_salary_min ?? ""));
  const [salaryMax, setSalaryMax] = useState(String(title?.base_salary_max ?? ""));
  const [currency, setCurrency] = useState(title?.currency ?? "EUR");
  const [incrementType, setIncrementType] = useState<IncrementType>(title?.annual_increment_type ?? "percentage");
  const [incrementValue, setIncrementValue] = useState(String(title?.annual_increment_value ?? 3));
  const [promotionIncrease, setPromotionIncrease] = useState(String(title?.promotion_salary_increase_pct ?? 15));
  const tracks = title?.promotion_tracks ?? [];
  const [targetId, setTargetId] = useState(String(tracks[0]?.target_title_id ?? ""));
  const [trackMonths, setTrackMonths] = useState(String(tracks[0]?.base_months ?? 36));
  const [targetIncrease, setTargetIncrease] = useState(String(tracks[0]?.target_salary_increase_pct ?? 15));
  const [trackChanged, setTrackChanged] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const nameRef = useRef<HTMLInputElement>(null);
  const dialogRef = useRef<HTMLElement>(null);

  useModalFocus(dialogRef, nameRef, onClose, saving);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (saving) return;
    setSaving(true);
    setError("");
    const payload: JobTitleInput = {
      name: name.trim(),
      label: label.trim(),
      degree_requirement: degree,
      base_salary_min: Number(salaryMin),
      base_salary_max: Number(salaryMax),
      currency: currency.trim().toUpperCase(),
      annual_increment_type: incrementType,
      annual_increment_value: Number(incrementValue),
      promotion_salary_increase_pct: Number(promotionIncrease),
      ...(trackChanged ? { promotion_track: { target_title_id: targetId ? Number(targetId) : null,
        base_months: Number(trackMonths), target_salary_increase_pct: Number(targetIncrease) } } : {}),
    };
    try {
      const saved = title
        ? await updateTitle(title.id, payload)
        : await createTitle(payload);
      onSaved(saved, !title);
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : "The title could not be saved.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="dialog-backdrop" onMouseDown={(event) => event.target === event.currentTarget && !saving && onClose()}>
      <section ref={dialogRef} className="form-dialog title-form-dialog" role="dialog" aria-modal="true" aria-labelledby="title-form-heading">
        <header className="form-dialog-header">
          <span className="form-dialog-icon"><BriefcaseBusiness size={19} /></span>
          <div><h2 id="title-form-heading">{t(title ? "Edit job title" : "Add job title")}</h2><p>{t("Maintain the role label, eligibility, and compensation band.")}</p></div>
          <button className="icon-button" onClick={onClose} disabled={saving} aria-label={t("Close")} type="button"><X size={18} /></button>
        </header>
        <form onSubmit={submit}>
          {title && (title.promotion_salary_increase_pct > 100 || (title.annual_increment_type === "percentage" && title.annual_increment_value > 100)) && <p role="status">{t("Existing percentages above 100% must be corrected before saving. Stored values have not been changed.")}</p>}
          <fieldset disabled={saving}><legend>{t("Identity and eligibility")}</legend><div className="form-grid">
            <label className="field"><span>{t("Code")}</span><input ref={nameRef} value={name} onChange={(event) => setName(event.target.value)} required maxLength={50} readOnly={title?.name === "Other"} placeholder="L6" /></label>
            <label className="field"><span>{t("Display name")}</span><input value={label} onChange={(event) => setLabel(event.target.value)} required maxLength={100} placeholder={t("Specialist")} /></label>
            <label className="field full"><span>{t("Minimum degree")}</span><select value={degree} onChange={(event) => setDegree(event.target.value as DegreeRequirement)}><option value="any">{t("Any degree")}</option><option value="BSc">BSc</option><option value="MSc">MSc</option><option value="PhD">PhD</option></select></label>
          </div></fieldset>
          <fieldset disabled={saving}><legend>{t("Compensation")}</legend><div className="form-grid">
            <label className="field"><span>{t("Minimum salary")}</span><input type="number" min="0" step="0.01" value={salaryMin} onChange={(event) => setSalaryMin(event.target.value)} required /></label>
            <label className="field"><span>{t("Maximum salary")}</span><input type="number" min="0.01" step="0.01" value={salaryMax} onChange={(event) => setSalaryMax(event.target.value)} required /></label>
            <label className="field full"><span>{t("Currency")}</span><input value={currency} onChange={(event) => setCurrency(event.target.value)} required minLength={3} maxLength={3} placeholder="EUR" /></label>
          </div></fieldset>
          <fieldset disabled={saving}><legend>{t("Progression defaults")}</legend><div className="form-grid">
            <label className="field"><span>{t("Annual increment")}</span><select value={incrementType} onChange={(event) => setIncrementType(event.target.value as IncrementType)}><option value="percentage">{t("Percentage")}</option><option value="fixed">{t("Fixed amount")}</option></select></label>
            <label className="field"><span>{incrementType === "percentage" ? t("Increment (%)") : t("Increment ({currency})", { currency: currency || t("currency") })}</span><input type="number" min="0" max={incrementType === "percentage" ? 100 : undefined} step="0.01" value={incrementValue} onChange={(event) => setIncrementValue(event.target.value)} required /></label>
            <label className="field full"><span>{t("Promotion salary increase (%)")}</span><input type="number" min="0" max="100" step="0.01" value={promotionIncrease} onChange={(event) => setPromotionIncrease(event.target.value)} required /></label>
          </div></fieldset>
          <fieldset disabled={saving || tracks.length > 1 || title?.name === "Other"}><legend>{t("Promotion track")}</legend><div className="form-grid">
            <label className="field full"><span>{t("Promotion target")}</span><select value={targetId} onChange={(event) => {
              setTargetId(event.target.value); setTrackChanged(true);
              const target = titles.find(item => String(item.id) === event.target.value);
              if (target) setTargetIncrease(String(target.promotion_salary_increase_pct));
            }}><option value="">{t("No promotion target")}</option>{titles.filter(item => item.id !== title?.id && item.name !== "Other").map(item => <option key={item.id} value={item.id}>{item.name} — {item.label}</option>)}</select></label>
            <label className="field"><span>{t("Base track duration (months)")}</span><input type="number" min="1" max="240" step="1" disabled={!targetId} required={!!targetId} value={trackMonths} onChange={(event) => { setTrackMonths(event.target.value); setTrackChanged(true); }} /></label>
            <label className="field"><span>{t("Target title salary increase (%)")}</span><input type="number" min="0" max="100" step="0.01" disabled={!targetId} required={!!targetId} value={targetIncrease} onChange={(event) => { setTargetIncrease(event.target.value); setTrackChanged(true); }} /></label>
          </div><p>{t("Configuring a target enables this track. No target leaves this title without an outgoing promotion track.")}</p><p>{t("The target increase applies to every promotion into the target title. Saving these settings does not approve any promotion.")}</p></fieldset>
          {tracks.length > 1 && <p role="status">{t("Multiple existing tracks are preserved. Resolve the configuration before changing a promotion target.")}</p>}
          {error && <div className="form-error" role="alert">{t(error)}</div>}
          <footer className="form-actions"><button className="button button-secondary" onClick={onClose} disabled={saving} type="button">{t("Cancel")}</button><button className="button button-primary" disabled={saving || !name.trim() || !label.trim() || !salaryMin || !salaryMax || !currency.trim()} type="submit">{t(saving ? "Saving..." : title ? "Save changes" : "Add title")}</button></footer>
        </form>
      </section>
    </div>
  );
}
