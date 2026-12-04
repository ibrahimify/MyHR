import { expect, test } from "@playwright/test";

test("settings language switching preserves unsaved organization data and user roles", async ({ page }) => {
  await page.goto("/settings");
  const organizationName = page.locator(".recognition-form input").first();
  await organizationName.fill("Synthetic {count} organization");
  await page.locator(".language-select select").selectOption("hu");
  await expect(organizationName).toHaveValue("Synthetic {count} organization");
  await expect(page.getByRole("heading", { level: 1 })).not.toHaveText("Organization settings");
  await page.getByRole("tab").nth(6).click();
  const role = page.locator("tbody select").first();
  const originalRole = await role.inputValue();
  const username = await page.locator("tbody small").first().innerText();
  await page.locator(".language-select select").selectOption("ar");
  await expect(role).toHaveValue(originalRole);
  await expect(page.locator("tbody small").first()).toHaveText(username);
  await expect(page.locator('input[type="email"]')).toHaveAttribute("dir", "ltr");
});

test("edits tenant settings and protects the last administrator", async ({ page }) => {
  await page.goto("/settings");
  await expect(page.getByRole("heading", { name: "Settings", exact: true })).toBeVisible();
  await page.getByLabel("Organization name").fill("Synthetic organization");
  await page.getByRole("button", { name: "Save organization settings" }).click();
  await expect(page.getByRole("status")).toHaveText("Organization settings saved.");
  await page.reload();
  await expect(page.getByLabel("Organization name")).toHaveValue("Synthetic organization");
  await page.getByRole("tab", { name: "Users" }).click();
  await page.getByRole("button", { name: "Deactivate" }).first().click();
  await expect(page.getByRole("alert").filter({ hasText: "last active administrator" })).toBeVisible();
});

test("exposes salary ranges and reports as settings tabs", async ({ page }) => {
  await page.goto("/settings");
  const tabs = page.getByRole("tablist", { name: "Settings sections" });
  await expect(tabs.getByRole("tab", { name: "General" })).toBeVisible();
  await expect(tabs.getByRole("tab", { name: "Salary ranges" })).toBeVisible();
  await expect(tabs.getByRole("tab", { name: "Promotion rules" })).toBeVisible();
  await expect(tabs.getByRole("tab", { name: "Database" })).toBeVisible();
  await expect(tabs.getByRole("tab", { name: "Users" })).toBeVisible();

  await tabs.getByRole("tab", { name: "Salary ranges" }).click();
  await expect(page.getByRole("heading", { name: "Salary Range Configuration" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Save Salary Ranges" })).toBeVisible();

  await tabs.getByRole("tab", { name: "Promotion rules" }).click();
  await expect(page.getByRole("heading", { name: "Promotion rules", level: 2 })).toBeVisible();
  await page.getByRole("button", { name: "Edit rule" }).first().click();
  const ruleDialog = page.getByRole("dialog", { name: "Edit promotion rule" });
  await expect(ruleDialog.getByLabel("Base duration in months")).toBeFocused();
  await ruleDialog.getByLabel("Base duration in months").fill("24");
  await ruleDialog.getByRole("button", { name: "Save rule" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Promotion rule updated" })).toBeVisible();

  await tabs.getByRole("tab", { name: "Database" }).click();
  await expect(page.getByRole("heading", { name: "Yearly reports", level: 1 })).toBeVisible();
  await page.getByLabel("Employee status").selectOption("active");
  await page.getByRole("button", { name: "Prepare report" }).click();
  await expect(page.getByRole("heading", { name: "Monthly activity" })).toBeVisible();

  await tabs.getByRole("tab", { name: "Users" }).click();
  await expect(page.getByRole("heading", { name: "Users", level: 2 })).toBeVisible();
});

test("hides settings when access is denied", async ({ page }) => {
  await page.route("**/api/settings", route => route.fulfill({ status: 403, json: { detail: "Only administrators can inspect audit logs." } }));
  await page.goto("/settings");
  await expect(page.getByRole("alert").filter({ hasText: "Only administrators" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Save organization settings" })).toHaveCount(0);
});

test("desktop settings expose eight sections and save only the selected policy fields", async ({ page }) => {
  const response = await page.request.get("http://127.0.0.1:8100/api/titles");
  const titles = (await response.json()).items;
  const target = titles[0];
  const patches: Record<string, unknown>[] = [];
  await page.route(`**/api/titles/${target.id}`, route => {
    if (route.request().method() !== "PATCH") return route.continue();
    const changes = route.request().postDataJSON(); patches.push(changes);
    return route.fulfill({ json: { ...target, ...changes } });
  });
  await page.goto("/settings");
  const tabs = page.getByRole("tablist", { name: "Settings sections" });
  await expect(tabs.getByRole("tab")).toHaveCount(8);
  await tabs.getByRole("tab", { name: "Policy Summary", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Configuration Review" })).toBeVisible();
  await tabs.getByRole("tab", { name: "Level Management", exact: true }).click();
  await expect(page.locator(".settings-table-scroll tbody tr")).toHaveCount(titles.length);
  await tabs.getByRole("tab", { name: "Salary ranges", exact: true }).click();
  await page.locator(`[name="min-${target.id}"]`).fill(String(target.base_salary_min + 1));
  await page.getByRole("button", { name: "Save Salary Ranges", exact: true }).click();
  await expect(page.getByRole("status")).toHaveText("Configuration saved.");
  expect(patches[0]).toEqual({ base_salary_min: target.base_salary_min + 1, base_salary_max: target.base_salary_max, currency: target.currency });
  await tabs.getByRole("tab", { name: "Annual Increment", exact: true }).click();
  await page.locator(`[name="value-${target.id}"]`).fill("4");
  await page.getByRole("button", { name: "Save Annual Increment Rules", exact: true }).click();
  await expect(page.getByRole("status")).toHaveText("Configuration saved.");
  expect(patches[1]).toEqual({ annual_increment_type: target.annual_increment_type, annual_increment_value: 4 });
});
