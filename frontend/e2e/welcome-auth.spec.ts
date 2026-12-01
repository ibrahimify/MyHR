import { expect, test } from "@playwright/test";

test("the public page stays public and the workspace redirects to sign in", async ({ page }) => {
  await page.goto("/welcome");
  await expect(page.getByRole("heading", { name: "MyHR", level: 1 })).toBeVisible();
  await expect(page.getByRole("link", { name: "Download for Windows" })).toHaveAttribute("href", "https://downloads.invalid/MyHR-Setup.exe");
  await expect(page.getByText("Unsigned preview")).toHaveCount(0);
  await page.getByRole("link", { name: "Use web version" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
});

test("the login screen opens in light mode even with a stored dark workspace theme", async ({ page }) => {
  await page.addInitScript(() => window.localStorage.setItem("myhr-theme", "dark"));
  await page.goto("/login");
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await expect(page.getByRole("button", { name: "Show password" })).toBeVisible();
  await page.getByRole("button", { name: "Show password" }).click();
  await expect(page.locator('input[name="password"]')).toHaveAttribute("type", "text");
  await page.getByRole("button", { name: "Hide password" }).click();
  await expect(page.locator('input[name="password"]')).toHaveAttribute("type", "password");
});
