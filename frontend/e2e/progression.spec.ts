import { expect, test } from "@playwright/test";

test("pages complete history and searches beyond the first hundred events", async ({ page }) => {
  const requested: string[] = [];
  await page.route("**/api/progression/history?*", async route => {
    const params = new URL(route.request().url()).searchParams;
    const current = Number(params.get("page"));
    const search = params.get("search") ?? "";
    requested.push(`${current}:${search}`);
    const index = search ? 125 : (current - 1) * 25;
    await route.fulfill({ json: { page: current, page_size: 25, total: search ? 1 : 126, items: [{
      id: index + 1, kind: "increment", occurred_at: "2026-01-01T00:00:00",
      employee_id: 1, employee_ref: "SYN-001", name: `Synthetic person ${index}`,
      salary_before: 2000, salary_after: 2100, from_title: null, to_title: null,
      approved_by: "Synthetic administrator", notes: `Synthetic event ${index}`,
    }] } });
  });
  await page.goto("/promotions");
  await page.getByRole("tab", { name: "History", exact: true }).click();
  const history = page.getByRole("region", { name: "Progression history", exact: true });
  await expect(history).toContainText("126 progression events");
  await expect(history).toContainText("Approved by: Synthetic administrator");
  await history.getByRole("button", { name: "Next", exact: true }).click();
  await expect(history).toContainText("Page 2 of 6");
  await expect(history).toContainText("Synthetic person 25");
  await page.getByLabel("Search progression").fill("event 125");
  await expect(history).toContainText("Synthetic event 125");
  await expect(history).toContainText("Page 1 of 1");
  await expect(history.getByRole("button", { name: "Next", exact: true })).toBeDisabled();
  expect(requested).toContain("1:event 125");
  await page.getByLabel("Language").selectOption("ar");
  await expect(page.getByText("اعتمد بواسطة: Synthetic administrator", { exact: true })).toBeVisible();
  await expect(page.getByText("SYN-001", { exact: true })).toBeVisible();
});

test("edits a policy, reviews a promotion and applies one annual increment", async ({ page }, testInfo) => {
  await page.goto("/promotions");
  await page.getByRole("tab", { name: "Rules", exact: true }).click();
  await page.getByRole("button", { name: "Edit rule" }).click();
  let dialog = page.getByRole("dialog", { name: "Edit promotion rule" });
  await dialog.getByLabel("Base duration in months").fill("24");
  await dialog.getByLabel("Promotion salary increase (%)").fill("10");
  await dialog.getByRole("button", { name: "Save rule" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Promotion rule updated" })).toBeVisible();
  await page.getByRole("tab", { name: "Promotions", exact: true }).click();
  const employee = page.getByRole("article").filter({ hasText: "Grace Hopper" });
  await employee.getByRole("button", { name: "Review promotion" }).click();
  dialog = page.getByRole("dialog", { name: "Review promotion", exact: true });
  await expect(dialog.getByRole("button", { name: "Cancel" })).toBeFocused();
  await expect(dialog).toContainText("No performance review is recorded");
  await expect(dialog.getByRole("button", { name: "Approve", exact: true })).toBeDisabled();
  await dialog.getByLabel("I reviewed the evidence and salary change.").check();
  await dialog.getByLabel("Approval notes").fill("Synthetic manual approval");
  await dialog.getByRole("button", { name: "Approve", exact: true }).click();
  await expect(page.getByRole("status").filter({ hasText: "Grace Hopper: promotion approved" })).toBeVisible();
  await expect(employee).toHaveCount(0);
  await page.getByRole("tab", { name: "Salary increments" }).click();
  await employee.getByRole("button", { name: "Review increment" }).click();
  dialog = page.getByRole("dialog", { name: "Review increment", exact: true });
  await dialog.getByLabel("I reviewed the evidence and salary change.").check();
  await dialog.getByRole("button", { name: "Approve", exact: true }).click();
  await expect(page.getByRole("status").filter({ hasText: "Grace Hopper: increment approved" })).toBeVisible();
  await expect(employee).toHaveCount(0);
  await page.getByRole("tab", { name: "History", exact: true }).click();
  await expect(page.getByRole("article").filter({ hasText: "Grace Hopper" })).toHaveCount(2);
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("progression-desktop.png") });
  await page.setViewportSize({ width: 390, height: 844 });
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("progression-mobile.png") });
});

test("keeps a stale review open and shows the conflict without claiming success", async ({ page }) => {
  await page.route("**/api/progression/promotion/*/approve", (route) => route.fulfill({ status: 409, json: { detail: "The reviewed information changed." } }));
  await page.goto("/promotions");
  await page.getByRole("article").filter({ hasText: "Alan Turing" }).getByRole("button", { name: "Review promotion" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("I reviewed the evidence and salary change.").check();
  await dialog.getByRole("button", { name: "Approve", exact: true }).click();
  await expect(dialog.getByRole("alert")).toContainText("reviewed information changed");
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
});

test("reviews every due salary change before batch approval", async ({ page }) => {
  await page.goto("/promotions");
  await page.getByRole("tab", { name: "Salary increments" }).click();
  await page.getByRole("button", { name: "Review all due increments" }).click();
  const dialog = page.getByRole("dialog", { name: "Review all due increments" });
  await expect(dialog).toContainText("Alan Turing");
  await expect(dialog.getByRole("button", { name: "Approve listed increments" })).toBeDisabled();
  await dialog.getByLabel("I reviewed every listed salary change.").check();
  await dialog.getByRole("button", { name: "Approve listed increments" }).click();
  await expect(dialog).toHaveCount(0);
  await expect(page.getByText("No annual increments due.", { exact: true })).toBeVisible();
});
