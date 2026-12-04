import { expect, test } from "@playwright/test";

test("HR form capabilities omit protected fields while saving allowed work details", async ({ page }) => {
  await page.route("**/api/employees/options", async route => {
    const response = await route.fetch();
    await route.fulfill({ json: { ...await response.json(), can_edit_admin_fields: false } });
  });
  await page.goto("/");
  await page.getByRole("button", { name: /Ada Lovelace/ }).first().click();
  await page.getByRole("button", { name: "Edit", exact: true }).click();
  const form = page.getByRole("dialog");
  await expect(form.getByLabel("First name")).toBeDisabled();
  await expect(form.getByLabel("Base salary")).toBeDisabled();
  await expect(form.getByLabel("Personal email")).toHaveCount(0);
  await form.getByLabel("Position", { exact: false }).fill("Synthetic HR work update");
  const request = page.waitForRequest(request => /\/api\/employees\/\d+$/.test(request.url()) && request.method() === "PATCH");
  await form.getByRole("button", { name: "Save changes" }).click();
  const payload = (await request).postDataJSON();
  expect(payload.position).toBe("Synthetic HR work update");
  for (const key of ["first_name", "last_name", "degree", "title_id", "base_salary", "date_of_birth", "phone", "personal_email", "address"]) {
    expect(payload).not.toHaveProperty(key);
  }
  await expect(form).toHaveCount(0);
  await expect(page.getByRole("status")).toContainText("Ada Lovelace was updated");
});

test("admin form saves private fields and cannot close or change during a pending save", async ({ page }) => {
  let release!: () => void;
  const held = new Promise<void>(resolve => { release = resolve; });
  await page.route(/\/api\/employees\/\d+$/, async route => {
    if (route.request().method() !== "PATCH") return route.continue();
    await held;
    await route.continue();
  });
  await page.goto("/");
  await page.getByRole("button", { name: /Grace Hopper/ }).first().click();
  await page.getByRole("button", { name: "Edit", exact: true }).click();
  const form = page.getByRole("dialog");
  await form.getByLabel("Personal email").fill("synthetic-private@example.test");
  await form.getByLabel("Date of birth").fill("1980-01-02");
  await form.getByLabel("Address", { exact: false }).fill("Synthetic address");
  await form.getByRole("button", { name: "Save changes" }).click();
  await expect(form.getByLabel("First name")).toBeDisabled();
  await expect(form.getByRole("button", { name: "Close form" })).toBeDisabled();
  await page.keyboard.press("Escape");
  await expect(form).toBeVisible();
  release();
  await expect(form).toHaveCount(0);
  await expect(page.getByText("synthetic-private@example.test", { exact: true })).toBeVisible();
});

test("uses the real API for directory, search, filter, create, and edit", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");

  await expect(page.getByRole("heading", { name: "Employee Management", level: 1 })).toBeVisible();
  await expect(page.getByText("Showing 1-3 of 3 employees")).toBeVisible();
  await page.getByRole("button", { name: "View Ada Lovelace", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Ada Lovelace" })).toBeVisible();

  await expect(page.locator(".employee-table")).toBeHidden();
  await page.getByRole("button", { name: "Back to Employees", exact: true }).click();
  await expect(page.locator(".employee-table")).toBeVisible();

  await page.getByLabel("Search employees").fill("Grace Hopper");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.getByText("Showing 1-1 of 1 employees")).toBeVisible();
  await expect(page.getByRole("button", { name: "View Grace Hopper", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "View Grace Hopper", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Grace Hopper" })).toBeVisible();

  await page.getByLabel("Filter by organization unit").selectOption({ label: "Local Demo Engineering (department)" });
  await expect(page.getByText("Showing 1-1 of 1 employees")).toBeVisible();

  await page.getByLabel("Search employees").fill("");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await page.getByLabel("Status").selectOption("inactive");
  await expect(page.getByRole("heading", { name: "No matching employees" })).toBeVisible();
  await page.getByRole("button", { name: "Clear filters" }).click();
  await expect(page.getByText("Showing 1-3 of 3 employees")).toBeVisible();

  await page.getByRole("button", { name: "Add employee" }).click();
  const createDialog = page.getByRole("dialog", { name: "Add employee" });
  await expect(createDialog).toBeVisible();
  await createDialog.getByLabel("First name").fill("Katherine");
  await createDialog.getByLabel("Last name").fill("Johnson");
  await createDialog.getByLabel("Position").fill("Research Analyst");
  await createDialog.getByLabel("Join date").fill("2025-02-03");
  await createDialog.getByLabel("Base salary").fill("2800");
  await expect(createDialog.getByLabel("Starting title", { exact: true })).toHaveValue("DEMO-L1 - Local Demo Associate");
  await createDialog
    .getByLabel("Organization unit")
    .selectOption({ label: "Local Demo Engineering (department)" });
  await createDialog
    .getByLabel("Manager")
    .selectOption({ label: "Ada Lovelace (DEMO-EMP-0001)" });
  await createDialog.getByLabel("Work email").fill("katherine.johnson@example.test");
  await createDialog.getByRole("button", { name: "Add employee" }).click();
  await expect(page.getByRole("status")).toContainText("Katherine Johnson was added");

  await page.getByLabel("Search employees").fill("katherine.johnson@example.test");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.getByText("Showing 1-1 of 1 employees")).toBeVisible();
  await page.getByRole("button", { name: "View Katherine Johnson", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Katherine Johnson" })).toBeVisible();

  await page.getByLabel("Search employees").fill("Katherine");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await page.getByRole("button", { name: "View Katherine Johnson", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Katherine Johnson" })).toBeVisible();
  await page.getByRole("button", { name: "Edit", exact: true }).click();
  const editDialog = page.getByRole("dialog", { name: "Edit employee" });
  await editDialog.getByLabel("Position").fill("Senior Research Analyst");
  await editDialog.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByRole("status")).toContainText("Katherine Johnson was updated");
  await expect(page.locator(".profile-header").getByText("Senior Research Analyst", { exact: true })).toBeVisible();
});
