"use client";

import { CSSProperties, useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Building2,
  ChevronRight,
  CircleCheck,
  Network,
  Pencil,
  Plus,
  RefreshCw,
  ShieldCheck,
  Trash2,
  UserRound,
  UsersRound,
} from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { RequireAuth, useAuth } from "@/components/auth-provider";
import { OrgUnitForm } from "@/components/org-unit-form";
import { ApiError } from "@/lib/api";
import { deleteOrgUnit, listOrgUnits, OrgUnit, OrgUnitType } from "@/lib/org-units";
import { useModalFocus } from "@/lib/use-modal-focus";
import { useLanguage } from "@/components/language-provider";

const NEXT_TYPE: Partial<Record<OrgUnitType, OrgUnitType>> = {
  organization: "division",
  division: "department",
  department: "unit",
  unit: "team",
  team: "position",
};

export default function OrgHierarchyPage() {
  return <RequireAuth><OrgHierarchy /></RequireAuth>;
}

function OrgHierarchy() {
  const { t, language } = useLanguage();
  const number = (value: number) => value.toLocaleString(language);
  const { user } = useAuth();
  const [units, setUnits] = useState<OrgUnit[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [notice, setNotice] = useState<{ message: string; name: string } | null>(null);
  const [form, setForm] = useState<{ unit?: OrgUnit; parentId?: number | null; type?: OrgUnitType } | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<OrgUnit | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadUnits = useCallback((signal?: AbortSignal) => {
    setLoading(true);
    setError("");
    return listOrgUnits(signal)
      .then((rows) => {
        setUnits(rows);
        setSelectedId((current) => rows.some((row) => row.id === current)
          ? current
          : rows.find((row) => row.parent_id === null)?.id ?? rows[0]?.id ?? null);
      })
      .catch((reason) => {
        if (reason instanceof DOMException && reason.name === "AbortError") return;
        setError(reason instanceof Error ? reason.message : "Organization structure could not be loaded.");
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => void loadUnits(controller.signal), 0);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [loadUnits]);
  useEffect(() => {
    if (!notice) return;
    const timer = window.setTimeout(() => setNotice(null), 4500);
    return () => window.clearTimeout(timer);
  }, [notice]);

  const treeRows = useMemo(() => flattenTree(units), [units]);
  const selected = units.find((unit) => unit.id === selectedId) ?? null;
  const assigned = units.reduce((sum, unit) => sum + unit.employee_count, 0);

  async function confirmDelete() {
    if (!deleteTarget) return;
    setDeleting(true);
    setActionError("");
    try {
      await deleteOrgUnit(deleteTarget.id);
      setDeleteTarget(null);
      setNotice({ message: "{name} was deleted.", name: deleteTarget.name });
      await loadUnits();
    } catch (reason) {
      setActionError(reason instanceof ApiError ? reason.message : "The organization unit could not be deleted.");
      setDeleteTarget(null);
    } finally {
      setDeleting(false);
    }
  }

  function openAddForm() {
    const parent = selected && NEXT_TYPE[selected.unit_type]
      ? selected
      : units.find((candidate) => NEXT_TYPE[candidate.unit_type]);
    setForm(parent
      ? { parentId: parent.id, type: NEXT_TYPE[parent.unit_type] }
      : { type: "organization" });
  }

  return (
    <AppShell activePath="/org-hierarchy">
      <header className="page-header">
        <div><p className="breadcrumb">{t("People")} <ChevronRight size={13} /> {t("Org hierarchy")}</p><h1>{t("Organization hierarchy")}</h1><p>{t("Maintain reporting units, leadership, and structural relationships.")}</p></div>
        <div className="header-actions">
          <div className="environment-badge" title={t("Your organization is resolved from the signed-in account")}><ShieldCheck size={16} />{t(user ? "Secure workspace" : "Local development")}</div>
          <button className="button button-primary" onClick={openAddForm} type="button"><Plus size={17} />{t("Add unit")}</button>
        </div>
      </header>

      <section className="hierarchy-summary" aria-label={t("Structure summary")}>
        <div><Network size={18} /><span><b>{number(units.length)}</b><small>{t("Organization units")}</small></span></div>
        <div><UsersRound size={18} /><span><b>{number(assigned)}</b><small>{t("Direct assignments")}</small></span></div>
        <div><UserRound size={18} /><span><b>{number(units.filter((unit) => unit.head_employee_id).length)}</b><small>{t("Assigned leaders")}</small></span></div>
      </section>

      <section className="directory-panel hierarchy-panel" aria-label={t("Organization structure")}>
        <div className="panel-heading">
          <div><span className="panel-icon"><Building2 size={18} /></span><div><h2>{t("Structure")}</h2><p>{t("Select a unit to inspect its place in the organization.")}</p></div></div>
          <button className="icon-button" onClick={() => void loadUnits()} aria-label={t("Refresh hierarchy")} title={t("Refresh hierarchy")} type="button"><RefreshCw size={17} /></button>
        </div>
        {actionError && <div className="action-error" role="alert"><span>{t(actionError)}</span><button className="icon-button" onClick={() => setActionError("")} aria-label={t("Dismiss error")} type="button">&times;</button></div>}
        <div className="hierarchy-layout">
          <section className="tree-region" aria-busy={loading} aria-label={t("Organization units")}>
            {loading && <div className="hierarchy-loading"><span /><span /><span /></div>}
            {!loading && error && <div className="state-message error"><h3>{t("Structure unavailable")}</h3><p>{t(error)}</p><button className="button button-secondary" onClick={() => void loadUnits()} type="button">{t("Try again")}</button></div>}
            {!loading && !error && treeRows.length === 0 && <div className="state-message"><h3>{t("No structure yet")}</h3><p>{t("Add the organization root to begin the hierarchy.")}</p><button className="button button-secondary" onClick={() => setForm({ type: "organization" })} type="button">{t("Add root unit")}</button></div>}
            {!loading && !error && treeRows.map(({ unit, depth }) => (
              <button className={`tree-row ${selectedId === unit.id ? "selected" : ""}`} style={{ "--tree-depth": depth } as CSSProperties} onClick={() => setSelectedId(unit.id)} key={unit.id} type="button">
                <span className={`unit-symbol type-${unit.unit_type}`}><Building2 size={16} /></span>
                <span className="tree-copy"><b>{unit.name}</b><small>{t(titleCase(unit.unit_type))}{unit.head_name ? ` - ${unit.head_name}` : t(" - Leader unassigned")}</small></span>
                <span className="tree-count">{number(unit.child_count)}</span><ChevronRight size={16} />
              </button>
            ))}
          </section>
          <section className="unit-detail-region" aria-live="polite">
            {!selected && <div className="state-message"><h3>{t("Select a unit")}</h3><p>{t("Choose a node to inspect its reporting details.")}</p></div>}
            {selected && <article className="unit-detail">
              <header><span className={`unit-detail-icon type-${selected.unit_type}`}><Building2 size={22} /></span><div><p>{t(titleCase(selected.unit_type))}</p><h2>{selected.name}</h2><span>{selected.parent_name ? t("Reports within {name}", { name: selected.parent_name }) : t("Organization root")}</span></div></header>
              <dl className="unit-facts"><div><dt>{t("Unit head")}</dt><dd>{selected.head_name ?? t("Unassigned")}</dd></div><div><dt>{t("Parent unit")}</dt><dd>{selected.parent_name ?? t("None")}</dd></div><div><dt>{t("Direct employees")}</dt><dd>{number(selected.employee_count)}</dd></div><div><dt>{t("Child units")}</dt><dd>{number(selected.child_count)}</dd></div></dl>
              <div className="unit-actions">
                {NEXT_TYPE[selected.unit_type] && <button className="button button-secondary" onClick={() => setForm({ parentId: selected.id, type: NEXT_TYPE[selected.unit_type] })} type="button"><Plus size={16} />{t("Add child")}</button>}
                <button className="button button-secondary" onClick={() => setForm({ unit: selected })} type="button"><Pencil size={16} />{t("Edit")}</button>
                <button className="button button-danger" onClick={() => setDeleteTarget(selected)} type="button"><Trash2 size={16} />{t("Delete")}</button>
              </div>
              {(selected.child_count > 0 || selected.employee_count > 0) && <p className="unit-guardrail">{t("Move child units and employees before deleting this unit.")}</p>}
            </article>}
          </section>
        </div>
      </section>
      <footer className="page-footer"><ShieldCheck size={13} />{t("Organization access is resolved from the signed-in account.")}</footer>

      {form && <OrgUnitForm unit={form.unit} defaultParentId={form.parentId} defaultType={form.type} onClose={() => setForm(null)} onSaved={(saved, created) => { setForm(null); setNotice({ message: created ? "{name} was added." : "{name} was updated.", name: saved.name }); void loadUnits().then(() => setSelectedId(saved.id)); }} />}
      {deleteTarget && <DeleteUnitDialog unit={deleteTarget} deleting={deleting} onCancel={() => setDeleteTarget(null)} onConfirm={() => void confirmDelete()} />}
      {notice && <div className="toast" role="status"><CircleCheck size={18} />{t(notice.message, { name: notice.name })}</div>}
    </AppShell>
  );
}

function DeleteUnitDialog({ unit, deleting, onCancel, onConfirm }: { unit: OrgUnit; deleting: boolean; onCancel: () => void; onConfirm: () => void }) {
  const { t } = useLanguage();
  const dialogRef = useRef<HTMLElement>(null);
  const cancelRef = useRef<HTMLButtonElement>(null);
  useModalFocus(dialogRef, cancelRef, onCancel, deleting);
  return <div className="dialog-backdrop confirm-backdrop" onMouseDown={(event) => event.target === event.currentTarget && !deleting && onCancel()}><section ref={dialogRef} className="confirm-dialog" role="alertdialog" aria-modal="true" aria-labelledby="delete-unit-title"><span className="confirm-icon"><Trash2 size={20} /></span><h2 id="delete-unit-title">{t("Delete {name}?", { name: unit.name })}</h2><p>{t("This removes the unit from the organization structure. It cannot contain child units or employees.")}</p><div><button ref={cancelRef} className="button button-secondary" onClick={onCancel} disabled={deleting} type="button">{t("Cancel")}</button><button className="button button-danger" onClick={onConfirm} disabled={deleting} type="button">{t(deleting ? "Deleting..." : "Delete unit")}</button></div></section></div>;
}

function flattenTree(units: OrgUnit[]) {
  const children = new Map<number | null, OrgUnit[]>();
  for (const unit of units) children.set(unit.parent_id, [...(children.get(unit.parent_id) ?? []), unit]);
  for (const rows of children.values()) rows.sort((a, b) => a.name.localeCompare(b.name));
  const result: Array<{ unit: OrgUnit; depth: number }> = [];
  const visited = new Set<number>();
  function visit(unit: OrgUnit, depth: number) {
    if (visited.has(unit.id)) return;
    visited.add(unit.id);
    result.push({ unit, depth });
    for (const child of children.get(unit.id) ?? []) visit(child, depth + 1);
  }
  for (const root of children.get(null) ?? []) visit(root, 0);
  for (const unit of units) if (!visited.has(unit.id)) visit(unit, 0);
  return result;
}

function titleCase(value: string) {
  return value.charAt(0).toUpperCase() + value.slice(1);
}
