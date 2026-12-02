"use client";

import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import { Building2, X } from "lucide-react";
import { ApiError } from "@/lib/api";
import { useModalFocus } from "@/lib/use-modal-focus";
import { useLanguage } from "@/components/language-provider";
import {
  createOrgUnit,
  getOrgUnitOptions,
  OrgUnit,
  OrgUnitInput,
  OrgUnitOptions,
  OrgUnitType,
  updateOrgUnit,
} from "@/lib/org-units";

const TYPES: OrgUnitType[] = [
  "organization",
  "division",
  "department",
  "unit",
  "team",
  "position",
];
const PARENT_TYPE: Record<OrgUnitType, OrgUnitType | null> = {
  organization: null,
  division: "organization",
  department: "division",
  unit: "department",
  team: "unit",
  position: "team",
};

export function OrgUnitForm({
  unit,
  defaultParentId,
  defaultType,
  onClose,
  onSaved,
}: {
  unit?: OrgUnit;
  defaultParentId?: number | null;
  defaultType?: OrgUnitType;
  onClose: () => void;
  onSaved: (unit: OrgUnit, created: boolean) => void;
}) {
  const { t } = useLanguage();
  const [options, setOptions] = useState<OrgUnitOptions>({ units: [], employees: [] });
  const [name, setName] = useState(unit?.name ?? "");
  const [unitType, setUnitType] = useState<OrgUnitType>(unit?.unit_type ?? defaultType ?? "organization");
  const [parentId, setParentId] = useState<number | null>(unit?.parent_id ?? defaultParentId ?? null);
  const [headId, setHeadId] = useState<number | null>(unit?.head_employee_id ?? null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const nameRef = useRef<HTMLInputElement>(null);
  const dialogRef = useRef<HTMLElement>(null);

  useModalFocus(dialogRef, nameRef, onClose, saving);

  useEffect(() => {
    const controller = new AbortController();
    void getOrgUnitOptions(controller.signal)
      .then(setOptions)
      .catch((reason) => setError(reason instanceof Error ? reason.message : "Options could not be loaded."))
      .finally(() => setLoading(false));
    return () => controller.abort();
  }, []);

  const parentOptions = useMemo(() => {
    const requiredType = PARENT_TYPE[unitType];
    if (!requiredType) return [];
    return options.units.filter((candidate) =>
      candidate.unit_type === requiredType && candidate.id !== unit?.id,
    );
  }, [options.units, unit?.id, unitType]);

  const effectiveParentId = unitType === "organization"
    ? null
    : parentOptions.some((option) => option.id === parentId)
      ? parentId
      : parentOptions[0]?.id ?? null;

  const typeOptions = TYPES.map((type) => {
    const requiredParent = PARENT_TYPE[type];
    const rootExists = options.units.some(
      (candidate) => candidate.unit_type === "organization" && candidate.id !== unit?.id,
    );
    const parentExists = requiredParent === null || options.units.some(
      (candidate) => candidate.unit_type === requiredParent && candidate.id !== unit?.id,
    );
    return { type, disabled: (type === "organization" && rootExists) || !parentExists };
  });

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError("");
    const payload: OrgUnitInput = {
      name: name.trim(),
      unit_type: unitType,
      parent_id: effectiveParentId,
      head_employee_id: headId,
    };
    try {
      const saved = unit
        ? await updateOrgUnit(unit.id, payload)
        : await createOrgUnit(payload);
      onSaved(saved, !unit);
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : "The organization unit could not be saved.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="dialog-backdrop" onMouseDown={(event) => event.target === event.currentTarget && !saving && onClose()}>
      <section ref={dialogRef} className="form-dialog org-form-dialog" role="dialog" aria-modal="true" aria-labelledby="org-form-title">
        <header className="form-dialog-header">
          <span className="form-dialog-icon"><Building2 size={19} /></span>
          <div><h2 id="org-form-title">{t(unit ? "Edit organization unit" : "Add organization unit")}</h2><p>{t("Define one node in the reporting structure.")}</p></div>
          <button className="icon-button" onClick={onClose} disabled={saving} aria-label={t("Close")} type="button"><X size={18} /></button>
        </header>
        <form onSubmit={submit}>
          <div className="form-grid">
            <label className="field full"><span>{t("Name")}</span><input ref={nameRef} value={name} onChange={(event) => setName(event.target.value)} required maxLength={255} /></label>
            <label className="field"><span>{t("Type")}</span><select value={unitType} onChange={(event) => { const nextType = event.target.value as OrgUnitType; setUnitType(nextType); const required = PARENT_TYPE[nextType]; setParentId(required ? options.units.find((candidate) => candidate.unit_type === required && candidate.id !== unit?.id)?.id ?? null : null); }}>{typeOptions.map(({ type, disabled }) => <option key={type} value={type} disabled={disabled}>{t(titleCase(type))}</option>)}</select></label>
            <label className="field"><span>{t("Parent unit")}</span><select value={effectiveParentId ?? ""} onChange={(event) => setParentId(event.target.value ? Number(event.target.value) : null)} disabled={unitType === "organization"}><option value="">{t(unitType === "organization" ? "Root level" : "Select parent")}</option>{parentOptions.map((option) => <option key={option.id} value={option.id}>{option.name}</option>)}</select></label>
            <label className="field full"><span>{t("Unit head")}</span><select value={headId ?? ""} onChange={(event) => setHeadId(event.target.value ? Number(event.target.value) : null)}><option value="">{t("Unassigned")}</option>{options.employees.map((employee) => <option key={employee.id} value={employee.id}>{employee.label}</option>)}</select></label>
          </div>
          {error && <div className="form-error" role="alert">{t(error)}</div>}
          <footer className="form-actions"><button className="button button-secondary" onClick={onClose} disabled={saving} type="button">{t("Cancel")}</button><button className="button button-primary" disabled={saving || loading || !name.trim() || (unitType !== "organization" && effectiveParentId === null)} type="submit">{t(saving ? "Saving..." : unit ? "Save changes" : "Add unit")}</button></footer>
        </form>
      </section>
    </div>
  );
}

function titleCase(value: string) {
  return value.charAt(0).toUpperCase() + value.slice(1);
}
