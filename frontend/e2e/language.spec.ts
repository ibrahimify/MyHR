import { expect, test } from "@playwright/test";

test("navigation switches language and retains tenant names and employee data", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: /Ada Lovelace/ }).click();
  await expect(page.getByRole("heading", { name: "Ada Lovelace" })).toBeVisible();
  const select = page.locator(".language-select select");
  await select.selectOption("hu");
  await expect(page.locator("html")).toHaveAttribute("lang", "hu");
  await expect(page.locator('.nav-item[href="/"]')).not.toHaveText("Employees");
  await expect(page.getByRole("heading", { name: "Ada Lovelace" })).toBeVisible();
  await expect(page.getByRole("tab", { name: "Személyes adatok", exact: true })).toBeVisible();
  await page.reload();
  await expect(select).toHaveValue("hu");
  await page.getByRole("button", { name: /Ada Lovelace/ }).click();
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
