import { expect, test } from "@playwright/test";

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
