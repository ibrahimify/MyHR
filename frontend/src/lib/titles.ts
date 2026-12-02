import { apiRequest } from "@/lib/api";

export type DegreeRequirement = "any" | "BSc" | "MSc" | "PhD";
export type IncrementType = "percentage" | "fixed";
export type PromotionTrack = { id: number; target_title_id: number; base_months: number; is_active: boolean; target_salary_increase_pct: number };

export type JobTitle = {
  id: number;
  name: string;
  label: string;
  degree_requirement: DegreeRequirement;
  base_salary_min: number;
  base_salary_max: number;
  currency: string;
  annual_increment_type: IncrementType;
  annual_increment_value: number;
  promotion_salary_increase_pct: number;
  promotion_tracks?: PromotionTrack[];
  employee_count: number;
  incoming_rule_count: number;
  outgoing_rule_count: number;
  promotion_history_count: number;
  can_delete: boolean;
  created_at: string | null;
  updated_at: string | null;
};

export type JobTitleInput = Pick<
  JobTitle,
  | "name"
  | "label"
  | "degree_requirement"
  | "base_salary_min"
  | "base_salary_max"
  | "currency"
  | "annual_increment_type"
  | "annual_increment_value"
  | "promotion_salary_increase_pct"
> & { promotion_track?: { target_title_id: number | null; base_months: number; target_salary_increase_pct: number } };

export async function listTitles(signal?: AbortSignal): Promise<JobTitle[]> {
  const response = await apiRequest<{ items: JobTitle[] }>("/api/titles", { signal });
  return response.items;
}

export function createTitle(input: JobTitleInput): Promise<JobTitle> {
  return apiRequest<JobTitle>("/api/titles", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function updateTitle(id: number, input: JobTitleInput): Promise<JobTitle> {
  return apiRequest<JobTitle>(`/api/titles/${id}`, {
    method: "PATCH",
    body: JSON.stringify(input),
  });
}

export function deleteTitle(id: number): Promise<void> {
  return apiRequest<void>(`/api/titles/${id}`, { method: "DELETE" });
}
