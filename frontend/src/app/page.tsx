"use client";

import "./employee-parity.css";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  ChevronLeft,
  ChevronRight,
  CircleCheck,
  Eye,
  Mail,
  Pencil,
  Phone,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  UserRound,
  UsersRound,
  Trash2,
} from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { EmployeeForm } from "@/components/employee-form";
import { EmployeePerformance } from "@/components/employee-performance";
import { EmployeeHistory } from "@/components/employee-history";
import { EmployeeRaceVisual } from "@/components/employee-race";
import { useModalFocus } from "@/lib/use-modal-focus";
import { useLanguage } from "@/components/language-provider";
import { RequireAuth, useAuth } from "@/components/auth-provider";
import { apiDownload } from "@/lib/api";
import {
  ApiError,
  Employee,
  EmployeePage,
  EmployeeOption,
  getEmployeeOptions,
  getEmployee,
  listEmployees,
  deleteEmployee,
} from "@/lib/employees";

const PAGE_SIZE = 50;
const emptyPage: EmployeePage = {
  items: [],
  total: 0,
  page: 1,
  page_size: PAGE_SIZE,
  pages: 1,
};

export default function Home() {
  return (
    <RequireAuth>
      <EmployeeDirectory />
    </RequireAuth>
  );
}

function EmployeeDirectory() {
  const { user } = useAuth();
  const { t, language } = useLanguage();
  const [employees, setEmployees] = useState(emptyPage);
  const [searchDraft, setSearchDraft] = useState("");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [orgUnitId, setOrgUnitId] = useState("");
  const [unitChoices, setUnitChoices] = useState<EmployeeOption[] | null>(null);
  const [unitChoicesError, setUnitChoicesError] = useState("");
  const [unitChoicesRevision, setUnitChoicesRevision] = useState(0);
  const [canDelete, setCanDelete] = useState(false);
  const [exporting, setExporting] = useState(false);
  async function exportDirectory() {
    setExporting(true);
    try { const blob = await apiDownload(`/api/employees/export.csv?language=${language}`); const url = URL.createObjectURL(blob); const link = document.createElement("a"); link.href = url; link.download = "myhr-employees.csv"; link.click(); window.setTimeout(() => URL.revokeObjectURL(url), 1000); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Download failed."); }
    finally { setExporting(false); }
  }
  const [deleteTarget, setDeleteTarget] = useState<Employee | null>(null);
  const [page, setPage] = useState(1);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [selected, setSelected] = useState<Employee | null>(null);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [error, setError] = useState("");
  const [detailError, setDetailError] = useState("");
  const [formEmployee, setFormEmployee] = useState<Employee | null | undefined>(
    undefined,
  );
  const [notice, setNotice] = useState<{ key: string; name: string } | null>(null);
  const listRequestSequence = useRef(0);
  const detailRequestSequence = useRef(0);
  const linkedEmployee = useRef<number | null>(null);
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const timer = window.setTimeout(() => {
      if (/^[1-9]\d*$/.test(params.get("org_unit_id") ?? "")) setOrgUnitId(params.get("org_unit_id")!);
      if (/^[1-9]\d*$/.test(params.get("employee_id") ?? "")) { linkedEmployee.current = Number(params.get("employee_id")); setSelectedId(linkedEmployee.current); }
    }, 0);
    return () => window.clearTimeout(timer);
  }, []);

  const loadEmployees = useCallback(
    (signal?: AbortSignal) => {
      const requestSequence = ++listRequestSequence.current;
      setLoading(true);
      setError("");
      setSelectedId(null);
      setSelected(null);
      setDetailError("");
      return listEmployees({
        search,
        status,
        orgUnitId: orgUnitId ? Number(orgUnitId) : undefined,
        page,
        pageSize: PAGE_SIZE,
        signal,
      })
        .then((result) => {
          if (requestSequence !== listRequestSequence.current) return;
          setEmployees(result);
          setSelectedId(linkedEmployee.current);
          linkedEmployee.current = null;
        })
        .catch((reason) => {
          if (reason instanceof DOMException && reason.name === "AbortError")
            return;
          if (requestSequence !== listRequestSequence.current) return;
          setError(
            reason instanceof ApiError
              ? reason.message
              : reason instanceof Error
                ? reason.message
              : "Employees could not be loaded.",
          );
        })
        .finally(() => {
          if (requestSequence === listRequestSequence.current) {
            setLoading(false);
          }
        });
    },
    [page, search, status, orgUnitId],
  );

  useEffect(() => {
    const controller = new AbortController();
    getEmployeeOptions(controller.signal).then((options) => {
      if (!controller.signal.aborted) { setUnitChoices(options.org_units); setCanDelete(options.can_edit_admin_fields === true); setUnitChoicesError(""); }
    }).catch((reason) => {
      if (!controller.signal.aborted) { setCanDelete(false); setUnitChoicesError(reason instanceof ApiError ? reason.message : "Organization unit choices could not be loaded."); }
    });
    return () => controller.abort();
  }, [unitChoicesRevision]);
  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      void loadEmployees(controller.signal);
    }, 0);
    return () => {
      window.clearTimeout(timer);
      listRequestSequence.current += 1;
      controller.abort();
    };
  }, [loadEmployees]);
  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      const requestSequence = ++detailRequestSequence.current;
      setSelected(null);
      setDetailError("");
      if (selectedId === null) {
        setDetailLoading(false);
        return;
      }
      setDetailLoading(true);
      void getEmployee(selectedId, controller.signal)
        .then((employee) => {
          if (requestSequence === detailRequestSequence.current) {
            setSelected(employee);
          }
        })
        .catch((reason) => {
          if (reason instanceof DOMException && reason.name === "AbortError")
            return;
          if (requestSequence !== detailRequestSequence.current) return;
          setDetailError(
            reason instanceof ApiError
              ? reason.message
              : "Employee details could not be loaded.",
          );
        })
        .finally(() => {
          if (requestSequence === detailRequestSequence.current) {
            setDetailLoading(false);
          }
        });
    }, 0);
    return () => {
      window.clearTimeout(timer);
      detailRequestSequence.current += 1;
      controller.abort();
    };
  }, [selectedId]);
  useEffect(() => {
    if (!notice) return;
    const timer = window.setTimeout(() => setNotice(null), 4500);
    return () => window.clearTimeout(timer);
  }, [notice]);
  return (
    <AppShell activePath="/">
        <header className="page-header">
          <div>
            <h1 id="employees">{t("Employee Management")}</h1>
            <p>{t("Manage and view all employee records")}</p>
          </div>
          <div className="header-actions">
            <button
              className="button button-primary"
              type="button"
              onClick={() => setFormEmployee(null)}
            >
              <Plus size={17} />
              {t("Add employee")}
            </button>
          </div>
        </header>
        <section className="directory-panel" aria-label={t("Employee directory")}>
          <div className="panel-heading">
            <div>
              <span className="panel-icon"><UsersRound size={18} /></span>
              <div>
                <h2>{t("Employee directory")}</h2>
                <p>{t("Search the organization and inspect one record at a time.")}</p>
              </div>
            </div>
            <span className="record-count">
              {loading
                ? t("Loading")
                : employees.total === 0
                  ? t("{count} employees", { count: 0 })
                  : t("Showing {start}-{end} of {total} employees", {
                      start: (page - 1) * PAGE_SIZE + 1,
                      end: Math.min(page * PAGE_SIZE, employees.total),
                      total: employees.total,
                    })}
            </span>
          </div>
          <div className="toolbar">
            <form
              className="search-control"
              role="search"
              onSubmit={(event) => {
                event.preventDefault();
                setPage(1);
                setSearch(searchDraft.trim());
              }}
            >
              <Search size={17} aria-hidden="true" />
              <input
                aria-label={t("Search employees")}
                onChange={(event) => setSearchDraft(event.target.value)}
                placeholder={t("Search name, ID, position or work email")}
                value={searchDraft}
              />
              <button type="submit">{t("Search")}</button>
            </form>
            <label className="filter-control">
              <span>{t("Status")}</span>
              <select
                value={status}
                onChange={(event) => {
                  setStatus(event.target.value);
                  setPage(1);
                }}
              >
                <option value="">{t("All statuses")}</option>
                <option value="active">{t("Active")}</option>
                <option value="inactive">{t("Inactive")}</option>
                <option value="on_leave">{t("On leave")}</option>
                <option value="terminated">{t("Terminated")}</option>
              </select>
            </label>
            <label className="filter-control">
              <span>{t("Organization unit")}</span>
              <select aria-label={t("Filter by organization unit")} value={orgUnitId} disabled={!unitChoices || Boolean(unitChoicesError)} onChange={(event) => { setOrgUnitId(event.target.value); setPage(1); }}>
                <option value="">{t("All organization units")}</option>
                {(unitChoices ?? []).map((unit) => <option key={unit.id} value={unit.id}>{unit.label}</option>)}
              </select>
            </label>
          </div>
          {unitChoicesError && <p role="alert">{t(unitChoicesError)} <button className="button button-secondary" onClick={() => setUnitChoicesRevision(value => value + 1)}>{t("Retry organization unit choices")}</button></p>}
      {canDelete && <div className="diagram-tools"><button type="button" className="button button-secondary" disabled={exporting} onClick={() => void exportDirectory()}>{t("Export all employees CSV")}</button></div>}
      <div className={`directory-layout ${selected ? "profile-open" : ""}`}>
            <section
              className="list-region"
              aria-busy={loading}
              aria-label={t("Employees")}
              hidden={!!selected}
            >
              <div className="section-heading">
                <div>
                  <h3>{t("Directory")}</h3>
                  <p>
                    {loading
                      ? t("Loading records")
                      : t(employees.total === 1 ? "{count} employee" : "{count} employees", { count: employees.total })}
                  </p>
                </div>
                <button
                  className="icon-button"
                  onClick={() => loadEmployees()}
                  aria-label={t("Refresh employees")}
                  title={t("Refresh employees")}
                >
                  <RefreshCw size={17} />
                </button>
              </div>
              {loading && <ListSkeleton />}
              {!loading && error && (
                <StateMessage
                  kind="error"
                  title="Directory unavailable"
                  message={error}
                  action={() => loadEmployees()}
                />
              )}
              {!loading && !error && !employees.items.length && (
                <StateMessage
                  kind="empty"
                  title={
                    search || status || orgUnitId
                      ? "No matching employees"
                      : "No employees yet"
                  }
                  message={
                    search || status || orgUnitId
                      ? "Adjust the search, status or organization unit filter."
                      : "Add the first employee to this organization."
                  }
                  action={
                    search || status || orgUnitId
                      ? () => {
                          setSearchDraft("");
                          setSearch("");
                          setStatus("");
                          setOrgUnitId("");
                          setPage(1);
                        }
                      : () => setFormEmployee(null)
                  }
                  actionLabel={
                    search || status || orgUnitId ? "Clear filters" : "Add employee"
                  }
                />
              )}
              {!loading && !error && !!employees.items.length && (
                <div className="employee-table-scroll">
                  <table className="employee-table">
                    <thead>
                      <tr>
                        <th>{t("Employee ID")}</th>
                        <th>{t("Name")}</th>
                        <th>{t("Email")}</th>
                        <th>{t("Department")}</th>
                        <th>{t("Position")}</th>
                        <th>{t("Level")}</th>
                        <th>{t("Status")}</th>
                        <th className="employee-actions-col">{t("Actions")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {employees.items.map((employee) => (
                        <tr
                          key={employee.id}
                          className={selectedId === employee.id ? "selected" : ""}
                        >
                          <td>{employee.employee_id}</td>
                          <td><b>{employee.full_name}</b></td>
                          <td>{employee.work_email || "—"}</td>
                          <td>{employee.org_unit_name || "—"}</td>
                          <td>{employee.position || "—"}</td>
                          <td>
                            {employee.title_name
                              ? <span className="level-badge">{employee.title_name}</span>
                              : "—"}
                          </td>
                          <td><StatusBadge status={employee.status} /></td>
                          <td className="employee-actions-col">
                            <div className="employee-row-actions">
                              <button
                                className="icon-button"
                                type="button"
                                data-testid={`view-employee-${employee.id}`}
                                aria-label={t("View {name}", { name: employee.full_name })}
                                title={t("View")}
                                onClick={() => setSelectedId(employee.id)}
                              >
                                <Eye size={16} />
                              </button>
                              <button
                                className="icon-button"
                                type="button"
                                aria-label={t("Edit {name}", { name: employee.full_name })}
                                title={t("Edit")}
                                onClick={() => setFormEmployee(employee)}
                              >
                                <Pencil size={16} />
                              </button>
                              {canDelete && (
                                <button
                                  className="icon-button"
                                  type="button"
                                  aria-label={t("Delete {name}", { name: employee.full_name })}
                                  title={t("Delete")}
                                  onClick={() => setDeleteTarget(employee)}
                                >
                                  <Trash2 size={16} />
                                </button>
                              )}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              {!loading && !error && employees.total > 0 && (
                <footer className="pagination">
                  <span>
                    {t("Page {page} of {pages}", { page: employees.page, pages: employees.pages })}
                  </span>
                  <div>
                    <button
                      className="icon-button"
                      disabled={page <= 1}
                      onClick={() => setPage((value) => value - 1)}
                      aria-label={t("Previous page")}
                    >
                      {language === "ar" ? <ChevronRight size={17} /> : <ChevronLeft size={17} />}
                    </button>
                    <button
                      className="icon-button"
                      disabled={page >= employees.pages}
                      onClick={() => setPage((value) => value + 1)}
                      aria-label={t("Next page")}
                    >
                      {language === "ar" ? <ChevronLeft size={17} /> : <ChevronRight size={17} />}
                    </button>
                  </div>
                </footer>
              )}
            </section>
            <section
              className="detail-region"
              aria-busy={detailLoading}
              aria-live="polite"
              hidden={!selected && !detailLoading && !detailError}
            >
              {selected && (
                <button
                  className="button button-secondary back-to-employees"
                  type="button"
                  onClick={() => { setSelectedId(null); setSelected(null); }}
                >
                  <ChevronLeft size={16} />
                  {t("Back to Employees")}
                </button>
              )}
              {detailLoading && <DetailSkeleton />}
              {!detailLoading && detailError && (
                <StateMessage
                  kind="error"
                  title={t("Record unavailable")}
                  message={detailError}
                />
              )}
              {!detailLoading && !detailError && !selected && (
                <StateMessage
                  kind="empty"
                  title={t("Select an employee")}
                  message="Choose a record from the directory to inspect its work details."
                />
              )}
              {!detailLoading && !detailError && selected && (
                <EmployeeDetail
                  key={selected.id}
                  employee={selected}
                  onEdit={() => setFormEmployee(selected)}
                  onDelete={canDelete ? () => setDeleteTarget(selected) : undefined}
                />
              )}
            </section>
          </div>
        </section>
        <footer className="page-footer">
          <ShieldCheck size={13} />
          {t(user
            ? "Organization access is resolved from your verified account."
            : "Local development uses isolated demonstration data.")}
        </footer>
      {formEmployee !== undefined && (
        <EmployeeForm
          employee={formEmployee}
          onClose={() => setFormEmployee(undefined)}
          onSaved={(employee, created) => {
            setFormEmployee(undefined);
            setNotice(
              { key: created ? "{name} was added." : "{name} was updated.", name: employee.full_name },
            );
            setSelectedId(employee.id);
            setSelected(employee);
            linkedEmployee.current = employee.id;
            loadEmployees();
          }}
        />
      )}
      {deleteTarget && <DeleteEmployeeDialog employee={deleteTarget} onClose={() => setDeleteTarget(null)} onDeleted={() => {
        setDeleteTarget(null);
        setNotice({ key: "{name} was deleted.", name: deleteTarget.full_name });
        if (employees.items.length === 1 && page > 1) setPage(value => value - 1);
        else void loadEmployees();
      }} />}
      {notice && (
        <div className="toast" role="status">
          <CircleCheck size={18} />
          {t(notice.key, { name: notice.name })}
        </div>
      )}
    </AppShell>
  );
}

function EmployeeDetail({
  employee,
  onEdit,
  onDelete,
}: {
  employee: Employee;
  onEdit: () => void;
  onDelete?: () => void;
}) {
  const [profileTab, setProfileTab] = useState("personal");
  const { t, language } = useLanguage();
  const profileTabs = [["personal", "Personal details"], ["performance", "Performance"],
    ["promotions", "Promotion history"], ["commendations", "Commendations"], ["sanctions", "Sanctions"]] as const;
  return (
    <article className="employee-detail">
      <header className="profile-header">
        <span className="profile-avatar">{initials(employee.full_name)}</span>
        <div>
          <p>{employee.employee_id}</p>
          <h2>{employee.full_name}</h2>
          <span>{employee.position}</span>
        </div>
        <div className="profile-actions"><button
          className="button button-secondary"
          onClick={onEdit}
          type="button"
        >
          <Pencil size={16} />
          {t("Edit")}
        </button>
        {onDelete && <button className="button button-danger" type="button" onClick={onDelete}><Trash2 size={16} />{t("Delete employee")}</button>}
        </div>
      </header>
      <div role="tablist" aria-label={t("Employee profile")} className="employee-profile-tabs">
        {profileTabs.map(([value, label], index) => <button key={value} type="button" role="tab"
          id={`profile-tab-${value}`} aria-controls="employee-profile-panel" aria-selected={profileTab === value}
          tabIndex={profileTab === value ? 0 : -1} onClick={() => setProfileTab(value)}
          onKeyDown={event => {
            const forward = language === "ar" ? "ArrowLeft" : "ArrowRight";
            const backward = language === "ar" ? "ArrowRight" : "ArrowLeft";
            const next = event.key === forward ? (index + 1) % profileTabs.length : event.key === backward ? (index + profileTabs.length - 1) % profileTabs.length : event.key === "Home" ? 0 : event.key === "End" ? profileTabs.length - 1 : -1;
            if (next < 0) return;
            event.preventDefault(); setProfileTab(profileTabs[next][0]);
            document.getElementById(`profile-tab-${profileTabs[next][0]}`)?.focus();
          }}>{t(label)}</button>)}
      </div>
      <div id="employee-profile-panel" role="tabpanel" aria-labelledby={`profile-tab-${profileTab}`} tabIndex={0}>
      {profileTab === "personal" && <>
      <div className="profile-facts">
        <Fact label="Status">
          <StatusBadge status={employee.status} />
        </Fact>
        <Fact label="Joined">{formatDate(employee.join_date, language)}</Fact>
        <Fact label="Title">
          {employee.title_name || t("Title #{id}", { id: employee.title_id })}
        </Fact>
        <Fact label="Organization unit">
          {employee.org_unit_name ||
            (employee.org_unit_id
              ? t("Unit #{id}", { id: employee.org_unit_id })
              : t("Not assigned"))}
        </Fact>
        <Fact label="Manager">
          {employee.reports_to_id ? <a href={`/?employee_id=${employee.reports_to_id}`}>{employee.reports_to_name || t("Employee #{id}", { id: employee.reports_to_id })}</a> : employee.reports_to_name ||
            (employee.reports_to_id
              ? t("Employee #{id}", { id: employee.reports_to_id })
              : t("Not assigned"))}
        </Fact>
        <Fact label="Base salary">
          {formatCurrency(employee.base_salary, employee.title_currency, language)}
        </Fact>
      </div>
      <section className="contact-section work-contact">
        <h3>{t("Work contact")}</h3>
        <div>
          <span>
            <Mail size={16} />
            {employee.work_email || t("No work email")}
          </span>
          <span>
            <Phone size={16} />
            {employee.work_phone || t("No work phone")}
          </span>
        </div>
      </section>
      {employee.degree !== undefined && <section className="contact-section" aria-label={t("Personal details")}>
        <h3>{t("Personal details")}</h3>
        <dl className="personal-details">
          <div><dt>{t("Degree")}</dt><dd>{employee.degree}</dd></div>
          <div><dt>{t("Date of birth")}</dt><dd>{employee.date_of_birth ? formatDate(employee.date_of_birth, language) : t("Not recorded")}</dd></div>
          <div><dt>{t("Personal email")}</dt><dd>{employee.personal_email || t("Not recorded")}</dd></div>
          <div><dt>{t("Phone")}</dt><dd>{employee.phone || t("Not recorded")}</dd></div>
          <div><dt>{t("Address")}</dt><dd>{employee.address || t("Not recorded")}</dd></div>
        </dl>
      </section>}
      </>}
      {profileTab === "personal" && employee.race && (
        <section className="contact-section race-section" aria-label={t("Promotion race")}>
          <h3>{t("Promotion race")}</h3>
          <EmployeeRaceVisual race={employee.race} />
          <div className="profile-facts">
            <Fact label="Status">
              {employee.race.eligible
                ? t("Eligible now")
                : employee.race.months_remaining === null
                  ? t("Not on a promotion track")
                  : t("{count} months remaining", { count: employee.race.months_remaining })}
            </Fact>
            <Fact label="Months elapsed">
              {employee.race.months_elapsed ?? "-"}
            </Fact>
            <Fact label="Commendation credit">
              {t("{count} months", { count: employee.race.commendation_reduction })}
            </Fact>
            <Fact label="Sanction delay">
              {t("{count} months", { count: employee.race.sanction_addition })}
            </Fact>
          </div>
        </section>
      )}
      {profileTab === "performance" && <EmployeePerformance key={employee.id} employeeId={employee.id} />}
      {(profileTab === "promotions" || profileTab === "commendations" || profileTab === "sanctions") &&
        <EmployeeHistory key={`${employee.id}-${profileTab}`} employeeId={employee.id} kind={profileTab} />}
      </div>
    </article>
  );
}

function Fact({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  const { t } = useLanguage();
  return (
    <div className="fact">
      <span>{t(label)}</span>
      <div>{children}</div>
    </div>
  );
}
function StatusBadge({ status }: { status: Employee["status"] }) {
  const { t, language } = useLanguage();
  const label = status.replaceAll("_", " ");
  return (
    <span className={`status status-${status}`}>
      {language === "en" ? label : t(label[0].toUpperCase() + label.slice(1))}
    </span>
  );
}
function StateMessage({
  kind,
  title,
  message,
  action,
  actionLabel = "Try again",
}: {
  kind: "empty" | "error";
  title: string;
  message: string;
  action?: () => void;
  actionLabel?: string;
}) {
  const { t } = useLanguage();
  const Icon = kind === "error" ? AlertCircle : UserRound;
  return (
    <div className={`state-message ${kind}`}>
      <Icon size={25} />
      <h3>{t(title)}</h3>
      <p>{t(message)}</p>
      {action && (
        <button
          className="button button-secondary"
          onClick={action}
          type="button"
        >
          {t(actionLabel)}
        </button>
      )}
    </div>
  );
}
function ListSkeleton() {
  const { t } = useLanguage();
  return (
    <div className="skeleton-list" aria-label={t("Loading employees")}>
      {[1, 2, 3, 4, 5].map((item) => (
        <div key={item}>
          <i />
          <span>
            <b />
            <small />
          </span>
        </div>
      ))}
    </div>
  );
}
function DetailSkeleton() {
  const { t } = useLanguage();
  return (
    <div className="detail-skeleton" aria-label={t("Loading employee details")}>
      <i />
      <b />
      <span />
      <div>
        {[1, 2, 3, 4, 5, 6].map((item) => (
          <small key={item} />
        ))}
      </div>
    </div>
  );
}
function initials(name: string) {
  return (
    name
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part[0]?.toUpperCase())
      .join("") || "--"
  );
}
function formatDate(value?: string, locale = "en") {
  if (!value) return "Not recorded";
  const date = new Date(value);
  return Number.isNaN(date.valueOf())
    ? value
    : new Intl.DateTimeFormat(locale, { dateStyle: "medium" }).format(date);
}
function formatCurrency(value?: number, currency?: string, locale = "en") {
  return value === undefined
    ? "Not recorded"
    : currency
      ? new Intl.NumberFormat(locale, {
          style: "currency",
          currency,
          maximumFractionDigits: 0,
        }).format(value)
      : new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }).format(value);
}


function DeleteEmployeeDialog({ employee, onClose, onDeleted }: { employee: Employee; onClose: () => void; onDeleted: () => void }) {
  const { t } = useLanguage();
  const dialog = useRef<HTMLElement>(null);
  const cancel = useRef<HTMLButtonElement>(null);
  const [reference, setReference] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useModalFocus(dialog, cancel, onClose, busy);
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || reference.trim() !== employee.employee_id) return;
    setBusy(true); setError("");
    try { await deleteEmployee(employee.id, reference.trim()); onDeleted(); }
    catch (reason) { setError(reason instanceof ApiError ? reason.message : "The employee could not be deleted."); setBusy(false); }
  }
  return <div className="dialog-backdrop confirm-backdrop" onMouseDown={event => event.target === event.currentTarget && !busy && onClose()}><section ref={dialog} className="confirm-dialog employee-delete-dialog" role="alertdialog" aria-modal="true" aria-labelledby="delete-employee-heading"><h2 id="delete-employee-heading">{t("Delete employee {name}?", { name: employee.full_name })}</h2><p>{t("This permanently deletes the employee and their performance reviews, sanctions, promotion history and salary increment history. Manager and unit-head links are cleared. Award records and other recipients remain; audit records are retained.")}</p><p>{t("Type employee reference {reference} to confirm.", { reference: employee.employee_id })}</p><form onSubmit={event => void submit(event)}><label className="field">{t("Employee reference confirmation")}<input dir="ltr" value={reference} maxLength={20} autoComplete="off" required disabled={busy} onChange={event => setReference(event.target.value)} /></label>{error && <p role="alert">{t(error)}</p>}<div className="form-actions"><button ref={cancel} className="button button-secondary" type="button" disabled={busy} onClick={onClose}>{t("Cancel")}</button><button className="button button-danger" type="submit" disabled={busy || reference.trim() !== employee.employee_id}>{t(busy ? "Deleting..." : "Delete employee")}</button></div></form></section></div>;
}
