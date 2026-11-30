import { expect, test } from "@playwright/test";

test("filters audit events, inspects safe snapshots and downloads exports", async ({ page }, testInfo) => {
  await page.goto("/audit");
  await page.getByRole("combobox", { name: "Category", exact: true }).selectOption("settings");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.getByText(/\d+ matching events/)).toBeVisible();
  const [csv] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Export CSV" }).click()]);
  expect(csv.suggestedFilename()).toBe("myhr-audit.csv");
  await page.getByRole("combobox", { name: "Category", exact: true }).selectOption("other");
  await page.getByLabel("Search events").fill("audit.export");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await page.getByRole("button", { name: /Inspect event/ }).first().click();
  await expect(page.getByRole("region", { name: "Event snapshots" })).toContainText("Before");
  const [pdf] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Export PDF" }).click()]);
  expect(pdf.suggestedFilename()).toBe("myhr-audit.pdf");
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("audit-desktop.png") });
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.getByRole("button", { name: "Export CSV" })).not.toHaveCSS("font-size", "0px");
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("audit-mobile.png"), fullPage: true });
});

test("renders event HTML as text and handles audit denial", async ({ page }) => {
  await page.route("**/api/audit?**", (route) => route.fulfill({ json: { items: [{ id: 42, timestamp: "2026-01-01", actor: "test", action: "employee.update", description: '<img src=x onerror="alert(1)">', category: "employee" }], total: 1, page: 1, page_size: 50 } }));
  await page.goto("/audit");
  await expect(page.getByText('<img src=x onerror="alert(1)">', { exact: true })).toBeVisible();
  await expect(page.locator(".audit-events img")).toHaveCount(0);
  await page.unroute("**/api/audit?**");
  await page.route("**/api/audit?**", (route) => route.fulfill({ status: 403, json: { detail: "Only administrators can inspect audit logs." } }));
  await page.reload();
  await expect(page.getByRole("alert").filter({ hasText: "Only administrators" })).toContainText("Only administrators");
  await expect(page.getByRole("button", { name: "Export CSV" })).toHaveCount(0);
});

