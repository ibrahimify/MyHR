import { apiRequest, ApiError } from "@/lib/api";

export { ApiError } from "@/lib/api";

export type EmployeeStatus = "active" | "inactive" | "on_leave" | "terminated";
export type Degree = "BSc" | "MSc" | "PhD" | "Other";

type EmployeeWire = {
  id: number;
  employee_id: string;
  first_name: string;
  last_name: string;
  position: string;
  status: EmployeeStatus;
  title_id: number;
  org_unit_id: number | null;
  organization_id?: number;
  work_email?: string | null;
  work_phone?: string | null;
  join_date?: string;
  base_salary?: number;
  profile_picture?: string | null;
  linkedin_url?: string | null;
  reports_to_id?: number | null;
  created_at?: string;
  updated_at?: string;
  date_of_birth?: string | null;
  phone?: string | null;
  personal_email?: string | null;
  address?: string | null;
  degree?: Degree;
  race?: EmployeeRace | null;
};

export type EmployeeRace = {
  months_remaining: number | null;
  months_elapsed: number | null;
  commendation_reduction: number;
  sanction_addition: number;
  eligible: boolean;
  progress_pct?: number;
  race_start?: string | null;
  expected_promotion_date?: string | null;
  current_title?: string | null;
  next_title?: string | null;
  current_step_label?: string | null;
  steps?: { label: string; kind: string; completed: boolean; due_date: string | null; increment: string }[];
};

export type Employee = EmployeeWire & {
  full_name: string;
  title_name?: string;
  title_currency?: string;
  org_unit_name?: string;
  reports_to_name?: string;
  race?: EmployeeRace | null;
};

export type EmployeePage = {
  items: Employee[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
};

export type EmployeeInput = {
  first_name: string;
  last_name: string;
  degree: Degree;
  position: string;
  join_date: string;
  base_salary: number;
  status: EmployeeStatus;
  title_id?: number;
  work_email?: string | null;
  work_phone?: string | null;
  org_unit_id?: number | null;
  reports_to_id?: number | null;
  linkedin_url?: string | null;
  date_of_birth?: string | null;
  phone?: string | null;
  personal_email?: string | null;
  address?: string | null;
};

export type EmployeeOption = { id: number; label: string };
export type EmployeeOptions = {
  can_edit_admin_fields: boolean;
  starting_title_ids?: Record<Degree, number | null>;
  titles: EmployeeOption[];
  org_units: EmployeeOption[];
  managers: EmployeeOption[];
};

function normalize(employee: EmployeeWire): Employee {
  return {
    ...employee,
    full_name: `${employee.first_name} ${employee.last_name}`.trim(),
  };
}

export async function listEmployees(options: {
  search?: string;
  status?: string;
  orgUnitId?: number;
  page: number;
  pageSize: number;
  signal?: AbortSignal;
}): Promise<EmployeePage> {
  const params = new URLSearchParams({
    page: String(options.page),
    page_size: String(options.pageSize),
  });
  if (options.search) params.set("search", options.search);
  if (options.status) params.set("status", options.status);
  if (options.orgUnitId !== undefined) params.set("org_unit_id", String(options.orgUnitId));
  const result = await apiRequest<
    Omit<EmployeePage, "pages" | "items"> & { items: EmployeeWire[] }
  >(`/api/employees?${params}`, { signal: options.signal });
  return {
    ...result,
    items: result.items.map(normalize),
    pages: Math.max(1, Math.ceil(result.total / result.page_size)),
  };
}

export async function getEmployee(
  id: number,
  signal?: AbortSignal,
): Promise<Employee> {
  return normalize(
    await apiRequest<EmployeeWire>(`/api/employees/${id}`, { signal }),
  );
}

export async function getEmployeeOptions(
  signal?: AbortSignal,
): Promise<EmployeeOptions> {
  const options = await apiRequest<EmployeeOptions>("/api/employees/options", { signal });
  if (typeof options.can_edit_admin_fields !== "boolean") {
    throw new ApiError("Employee permissions could not be verified. Close and reopen the form to retry.", 0);
  }
  return options;
}

export async function createEmployee(input: EmployeeInput): Promise<Employee> {
  return normalize(
    await apiRequest<EmployeeWire>("/api/employees", {
      method: "POST",
      body: JSON.stringify(input),
    }),
  );
}

export async function updateEmployee(
  id: number,
  input: Partial<EmployeeInput>,
): Promise<Employee> {
  return normalize(
    await apiRequest<EmployeeWire>(`/api/employees/${id}`, {
      method: "PATCH",
      body: JSON.stringify(input),
    }),
  );
}


export async function deleteEmployee(id: number, employeeReference: string): Promise<void> {
  await apiRequest<void>(`/api/employees/${id}`, {
    method: "DELETE", body: JSON.stringify({ employee_reference: employeeReference }),
  });
}
