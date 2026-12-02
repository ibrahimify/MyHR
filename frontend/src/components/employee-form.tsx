"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import { useLanguage } from "@/components/language-provider";
import { LoaderCircle, X } from "lucide-react";
import { useModalFocus } from "@/lib/use-modal-focus";
import {
  ApiError,
  createEmployee,
  Degree,
  Employee,
  EmployeeOptions,
  EmployeeStatus,
  getEmployeeOptions,
  updateEmployee,
} from "@/lib/employees";

type Props = {
  employee: Employee | null;
  onClose: () => void;
  onSaved: (employee: Employee, created: boolean) => void;
};

const statuses: Array<{ value: EmployeeStatus; label: string }> = [
  { value: "active", label: "Active" },
  { value: "inactive", label: "Inactive" },
  { value: "on_leave", label: "On leave" },
  { value: "terminated", label: "Terminated" },
];

export function EmployeeForm({ employee, onClose, onSaved }: Props) {
  const { t } = useLanguage();
  const panelRef = useRef<HTMLDivElement>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [options, setOptions] = useState<EmployeeOptions | null>(null);
  const [optionsError, setOptionsError] = useState("");
  const [degree, setDegree] = useState<Degree | "">(employee?.degree ?? (employee ? "" : "BSc"));

  const closeRef = useRef<HTMLButtonElement>(null);
  useModalFocus(panelRef, closeRef, onClose, saving);
  const capabilityKnown = typeof options?.can_edit_admin_fields === "boolean";
  const canEditAdminFields = options?.can_edit_admin_fields === true;
  const canEditStandardFields = !employee || canEditAdminFields;
  const startingTitleId = degree ? options?.starting_title_ids?.[degree] : null;
  const startingTitle = options?.titles.find(title => title.id === startingTitleId);
  const missingStartingTitle = !employee && capabilityKnown && !startingTitle;

  useEffect(() => {
    const controller = new AbortController();
    getEmployeeOptions(controller.signal)
      .then(setOptions)
      .catch((reason) => {
        if (reason instanceof DOMException && reason.name === "AbortError")
          return;
        setOptionsError(
          reason instanceof ApiError
            ? reason.message
            : "Reference choices could not be loaded.",
        );
      });
    return () => controller.abort();
  }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving || !options || !capabilityKnown || optionsError || missingStartingTitle) return;
    setSaving(true);
    setError("");
    const data = new FormData(event.currentTarget);
    const optionalNumber = (name: string) => {
      const value = String(data.get(name) ?? "").trim();
      return value ? Number(value) : null;
    };
    const standardFields = () => ({
      first_name: String(data.get("first_name") ?? "").trim(),
      last_name: String(data.get("last_name") ?? "").trim(),
      degree: String(data.get("degree")) as Degree,
      base_salary: Number(data.get("base_salary")),
      title_id: Number(data.get("title_id")),
    });
    const workFields = {
      position: String(data.get("position") ?? "").trim(),
      join_date: String(data.get("join_date")),
      status: String(data.get("status")) as EmployeeStatus,
      work_email: String(data.get("work_email") ?? "").trim() || null,
      work_phone: String(data.get("work_phone") ?? "").trim() || null,
      linkedin_url: String(data.get("linkedin_url") ?? "").trim() || null,
      org_unit_id: optionalNumber("org_unit_id"),
      reports_to_id: optionalNumber("reports_to_id"),
    };
    const privateFields = canEditAdminFields ? {
      date_of_birth: String(data.get("date_of_birth") ?? "") || null,
      phone: String(data.get("phone") ?? "").trim() || null,
      personal_email: String(data.get("personal_email") ?? "").trim() || null,
      address: String(data.get("address") ?? "").trim() || null,
    } : {};
    try {
      const saved = employee
        ? await updateEmployee(employee.id, { ...workFields, ...(canEditAdminFields ? standardFields() : {}), ...privateFields })
        : await createEmployee({ ...workFields, ...standardFields(), ...privateFields });
      onSaved(saved, !employee);
    } catch (reason) {
      setError(
        reason instanceof ApiError
          ? reason.message
          : "The employee could not be saved.",
      );
      setSaving(false);
    }
  }

  const joined = employee?.join_date?.slice(0, 10) ?? "";
  return (
    <div
      className="dialog-backdrop"
      role="presentation"
      onMouseDown={(event) => event.target === event.currentTarget && !saving && onClose()}
    >
      <div
        className="dialog-panel"
        role="dialog"
        aria-modal="true"
        aria-labelledby="employee-form-title"
        tabIndex={-1}
        ref={panelRef}
      >
        <header className="dialog-header">
          <div>
            <p className="eyebrow">{t("Employee record")}</p>
            <h2 id="employee-form-title">
              {t(employee ? "Edit employee" : "Add employee")}
            </h2>
            <p>{t("Required fields are marked with an asterisk.")}</p>
          </div>
          <button
            className="icon-button"
            type="button"
            ref={closeRef}
            disabled={saving}
            onClick={onClose}
            aria-label={t("Close form")}
          >
            <X size={18} />
          </button>
        </header>
        <form className="employee-form" onSubmit={submit}>
          {(error || optionsError) && (
            <div className="form-alert" role="alert">
              {t(error || optionsError)}
            </div>
          )}
          <fieldset disabled={saving || !capabilityKnown}>
            <legend>{t("Identity")}</legend>
            <div className="form-grid">
              <Field
                label="First name"
                name="first_name"
                disabled={!canEditStandardFields}
                required
                defaultValue={employee?.first_name}
              />
              <Field
                label="Last name"
                name="last_name"
                disabled={!canEditStandardFields}
                required
                defaultValue={employee?.last_name}
              />
              <label className="field">
                <span>
                  {t("Degree")} <b>*</b>
                </span>
                <select
                  name="degree"
                  disabled={!canEditStandardFields}
                  required
                  value={degree}
                  onChange={event => setDegree(event.target.value as Degree)}
                >
                  {!canEditStandardFields && !employee?.degree && <option value="">{t("Administrator access required")}</option>}
                  {(["BSc", "MSc", "PhD", "Other"] as Degree[]).map((value) => (
                    <option key={value} value={value}>{t(value)}</option>
                  ))}
                </select>
                <small />
              </label>
            </div>
          </fieldset>
          <fieldset disabled={saving || !capabilityKnown}>
            <legend>{t("Employment")}</legend>
            <div className="form-grid">
              <Field
                label="Position"
                name="position"
                required
                defaultValue={employee?.position}
              />
              <Field
                label="Join date"
                name="join_date"
                type="date"
                required
                defaultValue={joined}
              />
              <Field
                label="Base salary"
                name="base_salary"
                disabled={!canEditStandardFields}
                type="number"
                min="0"
                step="0.01"
                required
                defaultValue={employee?.base_salary}
              />
              <label className="field">
                <span>
                  {t("Status")} <b>*</b>
                </span>
                <select
                  name="status"
                  required
                  defaultValue={employee?.status ?? "active"}
                >
                  {statuses.map((item) => (
                    <option key={item.value} value={item.value}>
                      {t(item.label)}
                    </option>
                  ))}
                </select>
                <small />
              </label>
              {employee ? <OptionField
                label="Title"
                name="title_id"
                disabled={!canEditStandardFields}
                required
                defaultValue={employee.title_id}
                options={options?.titles ?? []}
                loading={!options && !optionsError}
              /> : <label className="field"><span>{t("Starting title")} <b>*</b></span>
                <input readOnly value={startingTitle?.label ?? ""} aria-label={t("Starting title")} />
                {startingTitle && <input type="hidden" name="title_id" value={startingTitle.id} />}
                <small>{t("The starting title is determined by the selected degree and your organization's title configuration.")}</small>
                <small>{t("The newest title requiring the degree takes precedence; otherwise BSc starts at L7, MSc at L6 and PhD at L5. Other always starts at Other.")}</small>
              </label>}
              <OptionField
                label="Organization unit"
                name="org_unit_id"
                defaultValue={employee?.org_unit_id ?? undefined}
                options={options?.org_units ?? []}
                loading={!options && !optionsError}
                emptyLabel="Not assigned"
              />
              <OptionField
                label="Manager"
                name="reports_to_id"
                defaultValue={employee?.reports_to_id ?? undefined}
                options={(options?.managers ?? []).filter(
                  (item) => item.id !== employee?.id,
                )}
                loading={!options && !optionsError}
                emptyLabel="Not assigned"
              />
            </div>
          </fieldset>
          <fieldset disabled={saving || !capabilityKnown}>
            <legend>{t("Work contact")}</legend>
            <div className="form-grid">
              <Field
                label="Work email"
                name="work_email"
                type="email"
                dir="ltr"
                maxLength={255}
                defaultValue={employee?.work_email ?? undefined}
              />
              <Field
                label="Work phone"
                name="work_phone"
                type="tel"
                dir="ltr"
                maxLength={50}
                defaultValue={employee?.work_phone ?? undefined}
              />
              <Field label="LinkedIn URL" name="linkedin_url" type="url" dir="ltr" defaultValue={employee?.linkedin_url ?? ""} />
            </div>
          </fieldset>
          {canEditAdminFields && <fieldset disabled={saving}>
            <legend>{t("Private contact and personal details")}</legend>
            <p>{t("These fields are available only to administrators.")}</p>
            <div className="form-grid">
              <Field label="Date of birth" name="date_of_birth" type="date" defaultValue={employee?.date_of_birth?.slice(0, 10) ?? ""} />
              <Field label="Personal phone" name="phone" type="tel" dir="ltr" maxLength={50} defaultValue={employee?.phone ?? ""} />
              <Field label="Personal email" name="personal_email" type="email" dir="ltr" maxLength={255} defaultValue={employee?.personal_email ?? ""} />
              <Field label="Address" name="address" defaultValue={employee?.address ?? ""} />
            </div>
          </fieldset>}
          {employee && capabilityKnown && !canEditAdminFields && <p>{t("Personal and administrative fields require administrator access. You can update work details.")}</p>}
          {missingStartingTitle && <p role="alert">{t("The degree's starting title is not configured in this organization. Ask an administrator to configure job titles.")}</p>}
          <div className="dialog-actions">
            <button
              className="button button-secondary"
              type="button"
              disabled={saving}
              onClick={onClose}
            >
              {t("Cancel")}
            </button>
            <button
              className="button button-primary"
              disabled={saving || !options || !capabilityKnown || Boolean(optionsError) || missingStartingTitle}
              type="submit"
            >
              {saving && <LoaderCircle className="spin" size={17} />}
              {t(saving ? "Saving" : employee ? "Save changes" : "Add employee")}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

function Field({
  label,
  hint = "",
  ...props
}: React.InputHTMLAttributes<HTMLInputElement> & {
  label: string;
  hint?: string;
}) {
  const { t } = useLanguage();
  return (
    <label className="field">
      <span>
        {t(label)} {props.required && <b>*</b>}
      </span>
      <input {...props} />
      <small>{t(hint)}</small>
    </label>
  );
}

function OptionField({
  label,
  name,
  options,
  loading,
  required = false,
  defaultValue,
  emptyLabel,
  disabled = false,
}: {
  label: string;
  name: string;
  options: Array<{ id: number; label: string }>;
  loading: boolean;
  required?: boolean;
  defaultValue?: number;
  emptyLabel?: string;
  disabled?: boolean;
}) {
  const { t } = useLanguage();
  return (
    <label className="field">
      <span>
        {t(label)} {required && <b>*</b>}
      </span>
      <select
        key={`${name}:${loading ? "loading" : (defaultValue ?? "empty")}`}
        name={name}
        required={required}
        defaultValue={defaultValue ?? ""}
        disabled={loading || disabled}
      >
        <option value="">
          {t(loading ? "Loading choices" : (emptyLabel ?? "Select a value"))}
        </option>
        {options.map((option) => (
          <option key={option.id} value={option.id}>
            {option.label}
          </option>
        ))}
      </select>
      <small />
    </label>
  );
}
