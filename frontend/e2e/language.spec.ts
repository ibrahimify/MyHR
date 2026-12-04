import { expect, test } from "@playwright/test";

test("navigation switches language and retains tenant names and employee data", async ({ page }, testInfo) => {
  await page.goto("/");
  await page.getByRole("button", { name: /Ada Lovelace/ }).first().click();
  await expect(page.getByRole("heading", { name: "Ada Lovelace" })).toBeVisible();
  const select = page.locator(".language-select select");
  await select.selectOption("hu");
  await expect(page.locator("html")).toHaveAttribute("lang", "hu");
  await expect(page.locator('.nav-item[href="/"]')).not.toHaveText("Employees");
  await expect(page.getByRole("heading", { name: "Ada Lovelace" })).toBeVisible();
  await expect(page.locator(".panel-heading h2")).not.toHaveText("Employee directory");
  await page.locator(".header-actions .button-primary").click();
  const form = page.getByRole("dialog");
  await expect(form.locator("h2")).not.toHaveText("Add employee");
  await form.locator('[name="first_name"]').fill("Synthetic {count} employee");
  await form.locator('[name="degree"]').selectOption("Other");
  await form.locator('[name="status"]').selectOption("on_leave");
  await select.selectOption("ar");
  await expect(form.locator('[name="first_name"]')).toHaveValue("Synthetic {count} employee");
  await expect(form.locator('[name="degree"]')).toHaveValue("Other");
  await expect(form.locator('[name="status"]')).toHaveValue("on_leave");
  await expect(form.locator("h2")).not.toHaveText("Add employee");
  const formBounds = await form.boundingBox();
  const actionsBounds = await form.locator(".dialog-actions").boundingBox();
  expect(Math.abs(formBounds!.x - actionsBounds!.x)).toBeLessThan(2);
  expect(Math.abs(formBounds!.width - actionsBounds!.width)).toBeLessThan(2);
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("employee-form-arabic.png") });
  await form.locator(".dialog-header button").click();
  await page.locator(".profile-actions button").first().click();
  await expect(page.getByRole("dialog").locator("h2")).toHaveText("تعديل الموظف");
  await select.selectOption("hu");
  await expect(page.getByRole("dialog").locator("h2")).toHaveText("Munkavállaló szerkesztése");
  await page.getByRole("dialog").locator(".dialog-header button").click();
  await expect(page.getByRole("tab", { name: "Személyes adatok", exact: true })).toBeVisible();
  await page.reload();
  await expect(select).toHaveValue("hu");
  await page.getByRole("button", { name: /Ada Lovelace/ }).first().click();
  await select.selectOption("ar");
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  const personalTab = page.getByRole("tab").first();
  await expect(personalTab).not.toHaveText("Personal details");
  await personalTab.focus();
  await page.keyboard.press("ArrowLeft");
  await expect(page.getByRole("tab", { name: "الأداء", exact: true })).toBeFocused();
  const sidebar = await page.locator(".sidebar").boundingBox();
  const workspace = await page.locator(".workspace").boundingBox();
  expect(sidebar!.x).toBeGreaterThan(workspace!.x);
  await expect(page.getByRole("heading", { name: "Ada Lovelace" })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});

test("history translates structured descriptions and preserves references and notes", async ({ page }, testInfo) => {
  await page.route("**/api/employees/*/history/sanctions?*", route => route.fulfill({ json: {
    total: 1, items: [{ id: 1, occurred_at: "2026-12-02T00:00:00", heading: "verbal warning",
      detail: "SYNTH-REF · 2 months delay · Active", notes: "Unchanged English employee note {count}",
      sanction_type: "verbal_warning", reference: "SYNTH-REF", delay_months: 2, is_resolved: false }],
  } }));
  await page.goto("/");
  await page.getByRole("button", { name: /Ada Lovelace/ }).first().click();
  await page.getByRole("tab", { name: "Sanctions", exact: true }).click();
  const history = page.locator(".employee-history-list");
  await expect(history).toContainText("2 months delay");
  await page.locator(".language-select select").selectOption("hu");
  await expect(history).toContainText("Szóbeli figyelmeztetés");
  await expect(history).toContainText("2 hónap késleltetés");
  await page.locator(".language-select select").selectOption("ar");
  await expect(history).toContainText("إنذار شفهي");
  await expect(history).toContainText("SYNTH-REF");
  await expect(history).toContainText("Unchanged English employee note {count}");
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("employee-history-arabic-mobile.png"), fullPage: true });
});
