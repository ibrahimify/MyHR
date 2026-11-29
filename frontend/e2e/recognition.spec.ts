import { expect, test } from "@playwright/test";

test("issues individual and team awards and resolves a sanction", async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto("/commendations");
  await page.getByRole("button", { name: "Issue commendation" }).click();
  let dialog = page.getByRole("dialog", { name: "Issue commendation" });
  await expect(dialog.getByLabel("Title", { exact: true })).toBeFocused();
  await dialog.getByLabel("Title", { exact: true }).fill("Synthetic individual award");
  await dialog.getByLabel("Description").fill("Individual evidence");
  await dialog.getByRole("radio", { name: /Ada Lovelace/ }).check();
  await dialog.getByRole("button", { name: "Issue", exact: true }).click();
  await expect(page.getByRole("status").filter({ hasText: "was issued" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Synthetic individual award" })).toBeVisible();
  await page.getByRole("button", { name: "Issue commendation" }).click();
  dialog = page.getByRole("dialog");
  await dialog.getByLabel("Title", { exact: true }).fill("Synthetic team award");
  await dialog.getByLabel("Description").fill("Team evidence");
  await dialog.getByLabel("Category").selectOption("3");
  await dialog.getByLabel("Team award").check();
  await dialog.getByRole("checkbox", { name: /Ada Lovelace/ }).check();
  await dialog.getByRole("checkbox", { name: /Grace Hopper/ }).check();
  await dialog.getByRole("button", { name: "Issue", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Synthetic team award" })).toBeVisible();
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("commendations-desktop.png") });
  await page.getByRole("link", { name: "Sanctions", exact: true }).click();
  await page.getByRole("button", { name: "Issue sanction" }).click();
  dialog = page.getByRole("dialog");
  await dialog.getByLabel("Reason").fill("Synthetic sanction evidence");
  await dialog.getByLabel("Delay in months").fill("4");
  await dialog.getByRole("radio", { name: /Grace Hopper/ }).check();
  await dialog.getByRole("button", { name: "Issue", exact: true }).click();
  const record = page.getByRole("article").filter({ hasText: "Synthetic sanction evidence" });
  await expect(record).toContainText("4 month delay · Active");
  await record.getByRole("button", { name: "Resolve", exact: true }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Resolve sanction" }).click();
  await expect(record).toContainText("Resolved");
  await page.getByLabel("Status", { exact: true }).selectOption("active");
  await expect(record).toHaveCount(0);
  await page.getByLabel("Status", { exact: true }).selectOption("resolved");
  await expect(record).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("sanctions-mobile.png") });
});

test("prevents issuance when recipient choices fail", async ({ page }) => {
  await page.route("**/api/recognition/options", async (route) => {
    await route.fulfill({ status: 503, json: { detail: "Choices unavailable" } });
  });
  await page.goto("/commendations");
  await page.getByRole("button", { name: "Issue commendation" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByRole("alert")).toContainText("Choices unavailable");
  await expect(dialog.getByRole("button", { name: "Issue", exact: true })).toBeDisabled();
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
});

test("retains input and exposes server validation errors", async ({ page }) => {
  await page.route("**/api/sanctions", async (route) => {
    if (route.request().method() === "POST") await route.fulfill({ status: 422, json: { detail: "Employee is no longer active." } });
    else await route.continue();
  });
  await page.goto("/sanctions");
  await page.getByRole("button", { name: "Issue sanction" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Reason").fill("Preserved reason");
  await dialog.getByRole("radio", { name: /Alan Turing/ }).check();
  await dialog.getByRole("button", { name: "Issue", exact: true }).click();
  await expect(dialog.getByRole("alert")).toContainText("Employee is no longer active");
  await expect(dialog.getByLabel("Reason")).toHaveValue("Preserved reason");
});
