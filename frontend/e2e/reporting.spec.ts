import { expect, test } from "@playwright/test";

test("prepared reports and downloads follow the selected language", async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 1366, height: 768 });
  await page.goto("/reports");
  await page.getByRole("button", { name: "Prepare report" }).click();
  await expect(page.locator(".report-preview")).toContainText("Jan");
  for (const language of ["hu", "ar"]) {
    const response = page.waitForResponse(r => r.url().includes("/api/reports/yearly?") && new URL(r.url()).searchParams.get("language") === language);
    await page.locator(".language-select select").selectOption(language);
    const data = await (await response).json();
    await expect(page.locator(".report-preview")).toContainText(data.executive_summary);
    const exported = page.waitForResponse(r => r.url().includes("/api/reports/yearly?") && new URL(r.url()).searchParams.get("format") === "csv");
    const [download] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "CSV", exact: true }).click()]);
    expect(download.suggestedFilename()).toMatch(/\.csv$/);
    expect(new URL((await exported).url()).searchParams.get("language")).toBe(language);
    if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath(`prepared-report-${language}.png`) });
  }
});

test("shows the dashboard and generates filtered PDF and CSV reports", async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Dashboard", level: 1 })).toBeVisible();
  await expect(page.getByLabel("Workforce overview")).toContainText("Employees");
  await expect(page.getByRole("heading", { name: "Workforce by unit" })).toBeVisible();
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("dashboard-desktop.png") });
  await page.getByRole("link", { name: "Yearly reports" }).click();
  await page.getByLabel("Employee status").selectOption("active");
  await page.getByRole("button", { name: "Prepare report" }).click();
  await expect(page.getByRole("heading", { name: /MyHR Demo Organization/ })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Monthly activity" })).toBeVisible();
  const [pdf] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "PDF" }).click()]);
  expect(pdf.suggestedFilename()).toMatch(/\.pdf$/);
  const [csv] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "CSV" }).click()]);
  expect(csv.suggestedFilename()).toMatch(/\.csv$/);
  await page.getByLabel("Report type").selectOption("audit");
  await page.getByRole("button", { name: "Prepare report" }).click();
  await expect(page.getByRole("heading", { name: "Audit summary" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Monthly activity" })).toHaveCount(0);
  await page.setViewportSize({ width: 390, height: 844 });
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("reports-mobile.png") });
});

test("shows report access denial without exposing controls", async ({ page }) => {
  await page.route("**/api/reports/options", (route) => route.fulfill({ status: 403, json: { detail: "Only administrators can access reports." } }));
  await page.goto("/reports");
  await expect(page.getByRole("alert").filter({ hasText: "Only administrators" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Prepare report" })).toHaveCount(0);
});
