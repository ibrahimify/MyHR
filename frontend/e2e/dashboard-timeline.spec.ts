import { expect, test } from "@playwright/test";

test("timeline changes period and exposes exact values", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Workforce timeline" })).toBeVisible();
  await page.getByRole("combobox", { name: "Period", exact: true }).selectOption("week");
  await expect(page.getByRole("img", { name: /Headcount over the selected period/ })).toBeVisible();
  await page.getByText("Show exact values").click();
  await expect(page.getByRole("table", { name: /Workforce timeline/ }).locator("tbody tr")).toHaveCount(7);
  await page.getByRole("combobox", { name: "Measure" }).selectOption("promotions");
  await expect(page.getByRole("img", { name: /Promotions over the selected period/ })).toBeVisible();
  await expect(page.getByText(/not a reconstruction of past employment status/)).toBeVisible();
  if (process.env.CAPTURE_UI) await page.screenshot({ path: "test-results/dashboard-timeline-desktop.png" });
});

test("timeline remains usable on a narrow screen", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Workforce timeline" })).toBeVisible();
  await expect(page.getByRole("combobox", { name: "Period", exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  if (process.env.CAPTURE_UI) await page.screenshot({ path: "test-results/dashboard-timeline-mobile.png", fullPage: true });
});

test("an older response cannot replace the selected period", async ({ page }) => {
  let markRequested!: () => void;
  const requested = new Promise<void>((resolve) => { markRequested = resolve; });
  await page.route("**/api/dashboard/timeline?period=week", async (route) => {
    markRequested();
    await new Promise((resolve) => setTimeout(resolve, 900));
    await route.continue();
  });
  await page.goto("/dashboard");
  await expect(page.getByRole("img", { name: /Headcount over the selected period/ })).toBeVisible();
  const period = page.getByRole("combobox", { name: "Period", exact: true });
  await period.selectOption("week");
  await requested;
  await period.selectOption("year");
  await expect(page.getByRole("img", { name: /Headcount over the selected period/ })).toBeVisible();
  await page.getByText("Show exact values").click();
  const rows = page.getByRole("table", { name: /Workforce timeline/ }).locator("tbody tr");
  await expect(rows).toHaveCount(12);
  await page.waitForTimeout(1200);
  await expect(rows).toHaveCount(12);
});
