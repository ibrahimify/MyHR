import { expect, test } from "@playwright/test";

test("synthetic review shows evidence separately from generated truth", async ({ page }) => {
  const scenario = { index: 0, scenario_id: "development", population: "synthetic", mechanism: "test", employee_count: 240, dataset_seed: 1, split_seed: 2, model_seed: 3 };
  const job = { id: "00000000-0000-4000-8000-000000000001", scenario_index: 0, state: "completed", progress: 100, stage: "complete", error: null, created_at: "2026-01-01T00:00:00", result: { scenario, train_count: 100, model_fit_count: 90, validation_count: 50, test_count: 90, eligible_test_count: 90, residual_test_count: 80, review_budget_fraction: 0.1, model_estimators: 25, queue: [{ employee_id: "SYN-1", employment_track: "synthetic", source: "deterministic", reason: "Review this history", anomaly_score: null, priority: "rule" }], evidence_by_employee_id: { "SYN-1": { employee_id: "SYN-1", full_name: "Synthetic Person", employment_track: "synthetic", department: "Demo", role: "Demo", current_level: "L1", hire_date: "2020-01-01", events: [{ source_id: "EVENT-1", event_type: "promotion", effective_date: "2021-01-01", recorded_date: "2021-01-02", level_before: "L1", level_after: "L2", category: 3, policy_id: "POLICY-A", policy_version: "v1", recognized_service_months: 12, correction_of_event_id: "EVENT-0" }], calculations: [], limitations: ["Synthetic evidence only"] } }, comparisons: [{ representation: "policy_matched", label: "Policy-aware features", evaluation_count: 80, review_count: 8, true_positives: 0, false_positives: 8, false_negatives: 0, precision: 0, recall: null, average_precision: null, rare_legitimate_flagged: 0, rare_legitimate_count: 2 }], evaluation: { positive_count: 1, deterministic_alert_count: 1, ml_review_count: 0, true_positives: 1, false_positives: 0, false_negatives: 0 }, truth_cases: [{ employee_id: "SYN-1", category: "injected_error", labels: ["generated label"], policy_matched_flagged: true }] } };
  await page.route("**/api/synthetic-reviews/policy", route => route.fulfill({ json: { automatic_recovery: true, lease_minutes: 10 } }));
  await page.route("**/api/synthetic-reviews/scenarios", route => route.fulfill({ json: [scenario] }));
  await page.route("**/api/synthetic-reviews", route => route.fulfill({ json: [job] }));
  await page.route(`**/api/synthetic-reviews/${job.id}`, route => route.fulfill({ json: job }));
  await page.goto("/anomaly-review");
  await expect(page.getByText(/does not read or change employee records/)).toBeVisible();
  await page.getByLabel("Select a run").selectOption(job.id);
  await expect(page.getByRole("heading", { name: "Review queue" })).toBeVisible();
  await expect(page.getByText("generated label", { exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "SYN-1" }).click();
  await expect(page.getByText(/Synthetic Person/)).toBeVisible();
  await expect(page.getByText("Synthetic evidence only")).toBeVisible();
  await expect(page.getByText("POLICY-A / v1")).toBeVisible();
  await expect(page.getByText("EVENT-0")).toBeVisible();
  await page.getByRole("button", { name: "Method comparison" }).click();
  await expect(page.getByRole("progressbar", { name: "Policy-aware features recall" })).toHaveCount(0);
  await expect(page.getByRole("columnheader", { name: "Average precision" })).toBeVisible();
  await page.getByRole("button", { name: "Synthetic evaluation" }).click();
  await expect(page.getByText("generated label", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Export CSV" })).toBeVisible();
});
