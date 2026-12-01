import { expect, test } from "@playwright/test";

test("manages a job title through the shared workspace", async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/titles");

  await expect(page.getByRole("heading", { name: "Job titles", level: 1 })).toBeVisible();
  await expect(page.getByRole("link", { name: "Job titles" })).toHaveAttribute("aria-current", "page");
  await expect(page.getByRole("button", { name: /Local Demo Associate/ })).toBeVisible();

  const addButton = page.getByRole("button", { name: "Add title" });
  await addButton.click();
  const createDialog = page.getByRole("dialog", { name: "Add job title" });
  await expect(createDialog.getByLabel("Code")).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await expect(createDialog.getByRole("button", { name: "Close" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(createDialog).toHaveCount(0);
  await expect(addButton).toBeFocused();

  await addButton.click();
  const dialog = page.getByRole("dialog", { name: "Add job title" });
  await dialog.getByLabel("Code").fill("DEMO-L3");
  await dialog.getByLabel("Display name").fill("Local Demo Lead");
  await dialog.getByLabel("Minimum degree").selectOption("MSc");
  await dialog.getByLabel("Minimum salary").fill("5200");
  await dialog.getByLabel("Maximum salary").fill("6800");
  await dialog.getByLabel("Currency").fill("EUR");
  await dialog.getByLabel("Increment (%)").fill("4.5");
  await dialog.getByLabel("Promotion salary increase (%)").fill("20");
  await dialog.getByRole("button", { name: "Add title" }).click();
  await expect(page.getByRole("status")).toContainText("Local Demo Lead was added");

  await page.getByRole("button", { name: /Local Demo Lead/ }).click();
  await expect(page.getByRole("article").getByText("€5,200 - €6,800", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Edit" }).click();
  const editDialog = page.getByRole("dialog", { name: "Edit job title" });
  await editDialog.getByLabel("Display name").fill("Local Demo Team Lead");
  await editDialog.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByRole("status")).toContainText("Local Demo Team Lead was updated");

  await page.getByRole("button", { name: /Local Demo Team Lead/ }).click();
  await page.getByRole("button", { name: "Delete" }).click();
  const deleteDialog = page.getByRole("alertdialog", { name: "Delete Local Demo Team Lead?" });
  await expect(deleteDialog.getByRole("button", { name: "Cancel" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(deleteDialog).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Delete" })).toBeFocused();
  await page.getByRole("button", { name: "Delete" }).click();
  await page.getByRole("alertdialog", { name: "Delete Local Demo Team Lead?" }).getByRole("button", { name: "Delete title" }).click();
  await expect(page.getByRole("status")).toContainText("Local Demo Team Lead was deleted");
  await expect(page.getByRole("button", { name: /Local Demo Team Lead/ })).toHaveCount(0);

  if (process.env.CAPTURE_UI) {
    await hideDevelopmentOverlay(page);
    await page.screenshot({ path: testInfo.outputPath("titles-light-desktop.png"), fullPage: true });
    await page.getByRole("button", { name: "Use dark theme" }).click();
    await expect(page.getByRole("button", { name: "Add title" })).toHaveCSS("background-color", "rgb(159, 232, 112)");
    await page.screenshot({ path: testInfo.outputPath("titles-dark-desktop.png"), fullPage: true });
  }
});

test("keeps title management usable on a mobile viewport", async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/titles");
  await expect(page.getByRole("heading", { name: "Job titles", level: 1 })).toBeVisible();
  await expect(page.getByRole("button", { name: /Local Demo Associate/ })).toBeVisible();
  const dimensions = await page.evaluate(() => ({
    clientWidth: document.documentElement.clientWidth,
    scrollWidth: document.documentElement.scrollWidth,
  }));
  expect(dimensions.scrollWidth).toBeLessThanOrEqual(dimensions.clientWidth);
  if (process.env.CAPTURE_UI) {
    await hideDevelopmentOverlay(page);
    await page.screenshot({ path: testInfo.outputPath("titles-light-mobile.png"), fullPage: true });
  }
});

test("creates, edits and deletes a title in dark theme", async ({ page }) => {
  await page.goto("/titles");
  await page.getByRole("button", { name: "Use dark theme" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByRole("button", { name: "Add title" }).click();
  const create = page.getByRole("dialog", { name: "Add job title" });
  await create.getByLabel("Code").fill("DARK-L3");
  await create.getByLabel("Display name").fill("Dark Synthetic Lead");
  await create.getByLabel("Minimum salary").fill("5200");
  await create.getByLabel("Maximum salary").fill("6800");
  await create.getByRole("button", { name: "Add title" }).click();
  await expect(page.getByRole("status")).toContainText("Dark Synthetic Lead was added");
  await page.getByRole("button", { name: /Dark Synthetic Lead/ }).click();
  await page.getByRole("button", { name: "Edit" }).click();
  const edit = page.getByRole("dialog", { name: "Edit job title" });
  await edit.getByLabel("Display name").fill("Dark Synthetic Updated");
  await edit.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByRole("status")).toContainText("Dark Synthetic Updated was updated");
  await page.getByRole("button", { name: /Dark Synthetic Updated/ }).click();
  await page.getByRole("button", { name: "Delete" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Delete title" }).click();
  await expect(page.getByRole("status")).toContainText("Dark Synthetic Updated was deleted");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});

async function hideDevelopmentOverlay(page: import("@playwright/test").Page) {
  await page.locator("nextjs-portal").evaluateAll((portals) => {
    for (const portal of portals) (portal as HTMLElement).style.display = "none";
  });
}

test("keeps the newest title refresh when responses arrive out of order", async ({ page }) => {
  await page.goto("/titles");
  await expect(page.getByRole("button", { name: /Local Demo Associate/ })).toBeVisible();
  const response = await page.request.get("http://127.0.0.1:8100/api/titles");
  const original = await response.json();
  let releaseFirst!: () => void;
  const firstHeld = new Promise<void>((resolve) => { releaseFirst = resolve; });
  let markFirst!: () => void;
  const firstStarted = new Promise<void>((resolve) => { markFirst = resolve; });
  let count = 0;
  await page.route("**/api/titles", async (route) => {
    if (++count === 1) {
      markFirst();
      await firstHeld;
      await route.fulfill({ json: original });
    } else {
      await route.fulfill({ json: { ...original, items: original.items.map((title: { label: string }) => ({ ...title, label: "Newest title response" })) } });
    }
  });
  await page.getByRole("button", { name: "Refresh titles" }).click();
  await firstStarted;
  await page.getByRole("button", { name: "Refresh titles" }).click();
  await expect(page.getByRole("article").getByRole("heading", { name: "Newest title response" })).toBeVisible();
  const staleResponse = page.waitForResponse("**/api/titles");
  releaseFirst();
  await staleResponse;
  await expect(page.getByRole("article").getByRole("heading", { name: "Newest title response" })).toBeVisible();
});
