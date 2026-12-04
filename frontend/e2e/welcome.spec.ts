import { expect, test } from "@playwright/test";

test("the public page links to the verified preview and existing workspace", async ({ page }) => {
  await page.goto("/welcome");
  await expect(page.getByRole("heading", { name: "MyHR", level: 1 })).toBeVisible();
  await expect(page.getByRole("link", { name: "Download for Windows" })).toHaveAttribute("href", "https://github.com/ibrahimify/MyHR/releases/download/windows-preview-2026.12.01/MyHR-setup.exe");
  await expect(page.getByText("Unsigned preview")).toBeVisible();
  await expect(page.getByRole("link", { name: "LinkedIn" })).toHaveAttribute("href", "https://linkedin.com/in/ibrahimify");
  await page.getByRole("link", { name: "Use web version" }).click();
  await expect(page.getByRole("heading", { name: "Employee Management", level: 1 })).toBeVisible();
});

test("the public page fits a mobile viewport and its actions are keyboard accessible", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/welcome");
  await expect(page.getByRole("heading", { name: "MyHR", level: 1 })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "MyHR home" })).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Open workspace" })).toBeFocused();
});
