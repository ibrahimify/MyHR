import { expect, test } from "@playwright/test";

test("edits tenant settings and protects the last administrator", async ({ page }) => {
  await page.goto("/settings");
  await expect(page.getByRole("heading", { name: "Organization settings" })).toBeVisible();
  await page.getByLabel("Organization name").fill("Synthetic organization");
  await page.getByRole("button", { name: "Save organization settings" }).click();
  await expect(page.getByRole("status")).toHaveText("Organization settings saved.");
  await page.reload();
  await expect(page.getByLabel("Organization name")).toHaveValue("Synthetic organization");
  await page.getByRole("button", { name: "Deactivate" }).first().click();
  await expect(page.getByRole("alert").filter({ hasText: "last active administrator" })).toBeVisible();
});

test("hides settings when access is denied", async ({ page }) => {
  await page.route("**/api/settings", route => route.fulfill({ status: 403, json: { detail: "Only administrators can inspect audit logs." } }));
  await page.goto("/settings");
  await expect(page.getByRole("alert").filter({ hasText: "Only administrators" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Save organization settings" })).toHaveCount(0);
});
