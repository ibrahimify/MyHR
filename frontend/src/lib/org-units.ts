import { apiRequest } from "@/lib/api";

export type OrgUnitType =
  | "organization"
  | "division"
  | "department"
  | "unit"
  | "team"
  | "position";

export type OrgUnit = {
  id: number;
  name: string;
  unit_type: OrgUnitType;
  parent_id: number | null;
  parent_name: string | null;
  head_employee_id: number | null;
  head_name: string | null;
  employee_count: number;
  child_count: number;
  created_at: string | null;
  updated_at: string | null;
};

export type OrgUnitInput = {
  name: string;
  unit_type: OrgUnitType;
  parent_id: number | null;
  head_employee_id: number | null;
};

export type OrgUnitOptions = {
  units: Array<{ id: number; name: string; unit_type: OrgUnitType }>;
  employees: Array<{ id: number; label: string }>;
};

export async function listOrgUnits(signal?: AbortSignal): Promise<OrgUnit[]> {
  const response = await apiRequest<{ items: OrgUnit[] }>("/api/org-units", { signal });
  return response.items;
}

export function getOrgUnitOptions(signal?: AbortSignal): Promise<OrgUnitOptions> {
  return apiRequest<OrgUnitOptions>("/api/org-units/options", { signal });
}

export function createOrgUnit(input: OrgUnitInput): Promise<OrgUnit> {
  return apiRequest<OrgUnit>("/api/org-units", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function updateOrgUnit(id: number, input: Partial<OrgUnitInput>): Promise<OrgUnit> {
  return apiRequest<OrgUnit>(`/api/org-units/${id}`, {
    method: "PATCH",
    body: JSON.stringify(input),
  });
}

export function deleteOrgUnit(id: number): Promise<void> {
  return apiRequest<void>(`/api/org-units/${id}`, { method: "DELETE" });
}
