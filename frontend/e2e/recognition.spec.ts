import { expect, test, type Locator, type Page } from "@playwright/test";

test("recognition language changes preserve award evidence and selected recipients", async ({ page }) => {
  await page.goto("/commendations");
  await page.getByRole("button", { name: "Issue commendation" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Award title", { exact: true }).fill("Synthetic English award {count}");
  await dialog.getByLabel("Search employees").fill("Ada Lovelace");
  const recipient = dialog.getByRole("radio", { name: /Ada Lovelace/ });
  await recipient.check();
  // The selector is outside the modal focus trap; changing the preference
  // programmatically also exercises re-rendering an open form.
  await page.locator(".language-select select").selectOption("hu");
  await expect(dialog.locator('input[name="title"]')).toHaveValue("Synthetic English award {count}");
  await expect(recipient).toBeChecked();
  await page.locator(".language-select select").selectOption("ar");
  await expect(recipient).toBeChecked();
  await expect(dialog.locator("h2")).not.toHaveText("Issue commendation");
});

async function tabTo(page: Page, target: Locator) {
  for (let i = 0; i < 80; i++) {
    if (await target.evaluate((element) => element === document.activeElement)) return;
    await page.keyboard.press("Tab");
  }
  await expect(target).toBeFocused();
}

test("issues a commendation and issues and resolves a sanction using the keyboard", async ({ page }) => {
  await page.goto("/commendations");
  const issueAward = page.getByRole("button", { name: "Issue commendation" });
  await tabTo(page, issueAward);
  await page.keyboard.press("Enter");
  let dialog = page.getByRole("dialog", { name: "Issue commendation" });
  await expect(dialog.getByLabel("Award title", { exact: true })).toBeFocused();
  await page.keyboard.type("Keyboard Synthetic Award");
  await tabTo(page, dialog.getByLabel("Description"));
  await page.keyboard.type("Keyboard award evidence");
  await tabTo(page, dialog.getByLabel("Search employees"));
  await page.keyboard.type("Ada Lovelace");
  const awardRecipient = dialog.getByRole("radio", { name: /Ada Lovelace/ });
  await expect(awardRecipient).toBeEnabled();
  await tabTo(page, awardRecipient);
  await page.keyboard.press("Space");
  await tabTo(page, dialog.getByRole("button", { name: "Issue", exact: true }));
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "Keyboard Synthetic Award" })).toBeVisible();

  await page.goto("/sanctions");
  await tabTo(page, page.getByRole("button", { name: "Issue sanction" }));
  await page.keyboard.press("Enter");
  dialog = page.getByRole("dialog", { name: "Issue sanction" });
  await expect(dialog.getByLabel("Delay in months")).toBeFocused();
  await tabTo(page, dialog.getByLabel("Reason"));
  await page.keyboard.type("Keyboard sanction evidence");
  await tabTo(page, dialog.getByLabel("Search employees"));
  await page.keyboard.type("Grace Hopper");
  const sanctionRecipient = dialog.getByRole("radio", { name: /Grace Hopper/ });
  await expect(sanctionRecipient).toBeEnabled();
  await tabTo(page, sanctionRecipient);
  await page.keyboard.press("Space");
  await tabTo(page, dialog.getByRole("button", { name: "Issue", exact: true }));
  await page.keyboard.press("Enter");
  const record = page.getByRole("article").filter({ hasText: "Keyboard sanction evidence" });
  await expect(record).toContainText("Active");
  await tabTo(page, record.getByRole("button", { name: "Resolve" }));
  await page.keyboard.press("Enter");
  const confirm = page.getByRole("alertdialog", { name: "Resolve sanction?" });
  await expect(confirm.getByRole("button", { name: "Cancel" })).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(confirm.getByRole("button", { name: "Resolve sanction" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(record).toContainText("Resolved");
});

test("issues individual and team awards and resolves a sanction", async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto("/commendations");
  await page.getByRole("button", { name: "Issue commendation" }).click();
  let dialog = page.getByRole("dialog", { name: "Issue commendation" });
  await expect(dialog.getByLabel("Award title", { exact: true })).toBeFocused();
  await dialog.getByLabel("Award title", { exact: true }).fill("Synthetic individual award");
  await dialog.getByLabel("Description").fill("Individual evidence");
  await dialog.getByRole("radio", { name: /Ada Lovelace/ }).check();
  await dialog.getByRole("button", { name: "Issue", exact: true }).click();
  await expect(page.getByRole("status").filter({ hasText: "was issued" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Synthetic individual award" })).toBeVisible();
  await page.getByRole("button", { name: "Issue commendation" }).click();
  dialog = page.getByRole("dialog");
  await dialog.getByLabel("Award title", { exact: true }).fill("Synthetic team award");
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
