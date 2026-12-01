import { expect, test } from "@playwright/test";

test("dashboard analytics support level and custom date selection", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Promotion trend" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Employees by organization level" })).toBeVisible();
  await page.getByRole("combobox", { name: "Organization level" }).selectOption("team");
  await expect(page.getByText("Loading distribution...")).toBeHidden();
  await page.getByRole("combobox", { name: "Trend period" }).selectOption("custom");
  await page.getByLabel("Start date").fill("2024-01-01");
  await page.getByLabel("End date").fill("2024-02-01");
  await page.getByRole("button", { name: "Apply" }).click();
  await page.getByText("Show promotion values").click();
  await expect(page.getByRole("table", { name: "Promotion counts by UTC date interval" })).toBeVisible();
  if (process.env.CAPTURE_UI) await page.screenshot({ path: "test-results/dashboard-analytics-desktop.png", fullPage: true });
});

test("dashboard analytics fit a narrow screen", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Promotion trend" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Yearly reports" }).locator("svg")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  if (process.env.CAPTURE_UI) await page.screenshot({ path: "test-results/dashboard-analytics-mobile.png", fullPage: true });
});

test("an older distribution response cannot replace the selected level", async ({ page }) => {
  let markRequested!: () => void;
  const requested = new Promise<void>((resolve) => { markRequested = resolve; });
  await page.route("**/api/dashboard/organization-distribution?level=department", async (route) => {
    markRequested();
    await new Promise((resolve) => setTimeout(resolve, 900));
    await route.fulfill({ json: { level: "department", items: [{ name: "Stale department", count: 10 }] } });
  });
  await page.goto("/dashboard");
  const level = page.getByRole("combobox", { name: "Organization level" });
  await level.selectOption("department");
  await requested;
  await level.selectOption("team");
  await expect(page.getByText("Loading distribution...")).toBeHidden();
  await page.waitForTimeout(1200);
  await expect(page.getByText("Stale department")).toHaveCount(0);
});
