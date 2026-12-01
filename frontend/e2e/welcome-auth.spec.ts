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
