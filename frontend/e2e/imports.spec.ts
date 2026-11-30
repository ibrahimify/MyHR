import { expect, test } from "@playwright/test";
import { execFileSync } from "node:child_process";

test("imports desktop XLSX with forward managers and purges downloadable results", async ({ page }, testInfo) => {
  await page.goto("/imports");
  const [template] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Download XLSX template" }).click()]);
  expect(template.suggestedFilename()).toBe("myhr-import-template.xlsx");
  const marker = `X${Date.now()}`;
  const configured = await page.request.post("http://127.0.0.1:8100/api/titles", { data: { name: marker, label: "Synthetic onboarding entry", degree_requirement: "BSc", base_salary_min: 2000, base_salary_max: 3000, currency: "EUR", annual_increment_type: "percentage", annual_increment_value: 3, promotion_salary_increase_pct: 10 } });
  expect(configured.status(), await configured.text()).toBe(201);
  const base = { first_name: "Synthetic", last_name: "XLSX", department: marker, degree: "BSc", position: "Engineer", join_date: "2020-01-01", base_salary: "2600" };
  const rows = [{ ...base, employee_id: marker + "C", manager_employee_id: marker + "B", commendation_months: 3, active_sanction_months: 2, latest_performance_score: 80 }, { ...base, employee_id: marker + "B" }];
  const buffer = execFileSync(process.env.PYTHON_BIN || "python", ["e2e/workbook.py"], { input: JSON.stringify(rows) });
  await page.getByLabel("Employee CSV or XLSX", { exact: true }).setInputFiles({ name: "onboarding.xlsx", mimeType: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", buffer });
  await page.getByRole("button", { name: "Validate file" }).click();
  await expect(page.getByText("2 of 2 rows valid at preview.", { exact: false })).toBeVisible();
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Start background import" }).click();
  const status = page.getByRole("region", { name: "Import job status" });
  await expect(status.getByRole("status")).toContainText("completed", { timeout: 20000 });
  await expect(status).toContainText("2 imported");
  await expect(status).toContainText(marker + "C");
  const [results] = await Promise.all([page.waitForEvent("download"), status.getByRole("button", { name: "Download row results" }).click()]);
  expect(results.suggestedFilename()).toMatch(/results.csv$/);
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("xlsx-results.png"), fullPage: true });
  await status.getByRole("button", { name: "Purge saved row details" }).click();
  await expect(status.getByRole("status")).toContainText("purged");
  await expect(status.getByRole("button", { name: "Download row results" })).toHaveCount(0);
  await page.reload();
  await page.getByRole("button", { name: /Inspect import/ }).first().click();
  await expect(status.getByRole("status")).toContainText("purged");
});

test("cancels queued work and pages job history", async ({ page }) => {
  const id = "11111111-1111-4111-8111-111111111111";
  let state = "queued";
  const job = () => ({ id, state, total: 2, processed: 0, succeeded: 0, failed: 0, error: null, results: [], created_at: "2026-01-01", updated_at: "2026-01-01" });
  await page.route("**/api/imports?**", route => route.fulfill({ json: { items: [job()], total: 21 } }));
  await page.route(`**/api/imports/${id}`, async route => { await new Promise(resolve => setTimeout(resolve, 100)); return route.fulfill({ json: job() }); });
  await page.route(`**/api/imports/${id}/cancel`, route => { state = "cancelled"; return route.fulfill({ json: job() }); });
  await page.goto("/imports");
  await page.getByRole("button", { name: "Next jobs" }).click();
  await expect(page.getByText(/Page 2\. Select a job/)).toBeVisible();
  await page.getByRole("button", { name: /Inspect import/ }).click();
  await page.getByRole("button", { name: "Cancel remaining rows" }).click();
  await expect(page.getByRole("region", { name: "Import job status" }).getByRole("status")).toContainText("cancelled");
  await expect(page.getByRole("button", { name: "Cancel remaining rows" })).toHaveCount(0);
});

test("validates CSV and follows durable background import results", async ({ page }, testInfo) => {
  await page.goto("/imports");
  await expect(page.getByRole("heading", { name: "Import employees" })).toBeVisible();
  const [download] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Download CSV template" }).click()]);
  expect(download.suggestedFilename()).toBe("myhr-import-template.csv");
  // The disposable demo's first title is L7; obtain its tenant-owned ID.
  const response = await page.request.get("http://127.0.0.1:8100/api/employees/options");
  const options = await response.json();
  const title = options.titles[0];
  const marker = `import-${Date.now()}@example.test`;
  const csv = `first_name,last_name,degree,position,join_date,base_salary,title_id,work_email\nSynthetic,Import,BSc,Engineer,2024-01-01,2600,${title.id},${marker}\nDuplicate,Import,BSc,Engineer,2024-01-01,2600,${title.id},${marker}\nBad,Salary,BSc,Engineer,2024-01-01,NaN,${title.id},\n`;
  await page.getByLabel("Employee CSV or XLSX", { exact: true }).setInputFiles({ name: "employees.csv", mimeType: "text/csv", buffer: Buffer.from(csv) });
  await page.getByRole("button", { name: "Validate file" }).click();
  await expect(page.getByText("1 of 3 rows valid at preview.", { exact: false })).toBeVisible();
  await expect(page.getByRole("button", { name: "Start background import" })).toBeDisabled();
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Start background import" }).click();
  const status = page.getByRole("region", { name: "Import job status" });
  await expect(status.getByRole("status")).toContainText("completed with errors", { timeout: 20000 });
  await expect(status).toContainText("1 imported · 2 invalid");
  await expect(status.getByRole("cell", { name: /EMP-/ })).toHaveCount(1);
  await page.getByRole("button", { name: /Inspect import/ }).first().click();
  await expect(status.getByRole("status")).toContainText("completed with errors");
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("imports-desktop.png"), fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("imports-mobile.png"), fullPage: true });
});

test("rejects incomplete onboarding columns and hides unauthorized import controls", async ({ page }) => {
  await page.goto("/imports");
  await page.getByLabel("Employee CSV or XLSX", { exact: true }).setInputFiles({ name: "legacy.csv", mimeType: "text/csv", buffer: Buffer.from("first_name,department\nTest,Example") });
  await page.getByRole("button", { name: "Validate file" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Missing required columns" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Start background import" })).toHaveCount(0);
  await page.route("**/api/imports?**", (route) => route.fulfill({ status: 403, json: { detail: "Only administrators can import employees." } }));
  await page.reload();
  await expect(page.getByRole("alert").filter({ hasText: "Only administrators" })).toBeVisible();
  await expect(page.getByLabel("Employee CSV or XLSX", { exact: true })).toHaveCount(0);
});
