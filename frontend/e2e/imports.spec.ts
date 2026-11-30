import { expect, test } from "@playwright/test";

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
