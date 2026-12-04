import { expect, test } from "@playwright/test";

test("manages an organization unit through the shared workspace", async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/org-hierarchy");

  await expect(page.getByRole("heading", { name: "Organization hierarchy", level: 1 })).toBeVisible();
  await expect(page.getByRole("link", { name: "Org hierarchy" })).toHaveAttribute("aria-current", "page");
  await expect(page.getByRole("button", { name: /MyHR Demo Organization/ })).toBeVisible();
  await expect(page.getByRole("button", { name: /Local Demo Engineering/ })).toBeVisible();

  const addUnitButton = page.getByRole("button", { name: "Add unit" });
  await addUnitButton.click();
  const headerDialog = page.getByRole("dialog", { name: "Add organization unit" });
  await expect(headerDialog.getByLabel("Type")).toHaveValue("division");
  await expect(headerDialog.getByLabel("Name")).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await expect(headerDialog.getByRole("button", { name: "Close" })).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await expect(headerDialog.getByRole("button", { name: "Cancel" })).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(headerDialog.getByRole("button", { name: "Close" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(headerDialog).toHaveCount(0);
  await expect(addUnitButton).toBeFocused();

  await page.getByRole("button", { name: /MyHR Demo Organization/ }).click();
  const deleteButton = page.getByRole("button", { name: "Delete" });
  await deleteButton.click();
  const rootDeleteDialog = page.getByRole("alertdialog", { name: "Delete MyHR Demo Organization?" });
  await expect(rootDeleteDialog.getByRole("button", { name: "Cancel" })).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await expect(rootDeleteDialog.getByRole("button", { name: "Delete unit" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(rootDeleteDialog).toHaveCount(0);
  await expect(deleteButton).toBeFocused();
  await deleteButton.click();
  await rootDeleteDialog.getByRole("button", { name: "Delete unit" }).click();
  await expect(page.locator(".action-error")).toContainText("Reassign child units and employees");
  await expect(page.getByRole("button", { name: /MyHR Demo Organization/ })).toBeVisible();
  await page.getByRole("button", { name: "Dismiss error" }).click();

  await page.getByRole("button", { name: /Local Demo Engineering/ }).click();
  await expect(page.getByRole("heading", { name: "Local Demo Engineering" })).toBeVisible();
  await expect(page.locator(".unit-detail").getByText("Ada Lovelace", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Add child" }).click();

  const createDialog = page.getByRole("dialog", { name: "Add organization unit" });
  await expect(createDialog.getByLabel("Type")).toHaveValue("unit");
  await expect(createDialog.getByLabel("Parent unit")).toHaveValue(/\d+/);
  await createDialog.getByLabel("Name").fill("Platform Services");
  await createDialog.getByLabel("Unit head").selectOption({ label: "Grace Hopper (DEMO-EMP-0002)" });
  await createDialog.getByRole("button", { name: "Add unit" }).click();
  await expect(page.getByRole("status")).toContainText("Platform Services was added");

  await page.getByRole("button", { name: /Platform Services/ }).click();
  await page.getByRole("button", { name: "Edit" }).click();
  const editDialog = page.getByRole("dialog", { name: "Edit organization unit" });
  await editDialog.getByLabel("Name").fill("Platform Engineering");
  await editDialog.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByRole("status")).toContainText("Platform Engineering was updated");

  await page.getByRole("button", { name: /Platform Engineering/ }).click();
  await page.getByRole("button", { name: "Delete" }).click();
  const deleteDialog = page.getByRole("alertdialog", { name: "Delete Platform Engineering?" });
  await deleteDialog.getByRole("button", { name: "Delete unit" }).click();
  await expect(page.getByRole("status")).toContainText("Platform Engineering was deleted");
  await expect(page.getByRole("button", { name: /Platform Engineering/ })).toHaveCount(0);

  await page.getByRole("link", { name: "Employees", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Employee Management", level: 1 })).toBeVisible();

  if (process.env.CAPTURE_UI) {
    await page.goto("/org-hierarchy");
    await expect(page.getByRole("button", { name: /MyHR Demo Organization/ })).toBeVisible();
    await hideDevelopmentOverlay(page);
    await page.screenshot({ path: testInfo.outputPath("org-hierarchy-light-desktop.png"), fullPage: true });
    await page.getByRole("button", { name: "Use dark theme" }).click();
    await expect(page.getByRole("button", { name: "Add unit" })).toHaveCSS("background-color", "rgb(159, 232, 112)");
    await page.screenshot({ path: testInfo.outputPath("org-hierarchy-dark-desktop.png"), fullPage: true });
  }
});

test("keeps the hierarchy usable on a mobile viewport", async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/org-hierarchy");
  await expect(page.getByRole("heading", { name: "Organization hierarchy", level: 1 })).toBeVisible();
  await expect(page.getByRole("button", { name: /MyHR Demo Organization/ })).toBeVisible();
  const dimensions = await page.evaluate(() => ({
    clientWidth: document.documentElement.clientWidth,
    scrollWidth: document.documentElement.scrollWidth,
  }));
  expect(dimensions.scrollWidth).toBeLessThanOrEqual(dimensions.clientWidth);
  if (process.env.CAPTURE_UI) {
    await hideDevelopmentOverlay(page);
    await page.screenshot({ path: testInfo.outputPath("org-hierarchy-light-mobile.png"), fullPage: true });
  }
});

async function hideDevelopmentOverlay(page: import("@playwright/test").Page) {
  await page.locator("nextjs-portal").evaluateAll((portals) => {
    for (const portal of portals) (portal as HTMLElement).style.display = "none";
  });
}
