import { expect, test } from "@playwright/test";

test("timeline changes period and exposes exact values", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Workforce timeline" })).toBeVisible();
  await page.getByRole("combobox", { name: "Period", exact: true }).selectOption("week");
  await expect(page.getByRole("img", { name: /Workforce overview over the selected period/ })).toBeVisible();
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
  await expect(page.getByRole("img", { name: /Workforce overview over the selected period/ })).toBeVisible();
  const period = page.getByRole("combobox", { name: "Period", exact: true });
  await period.selectOption("week");
  await requested;
  await period.selectOption("year");
  await expect(page.getByRole("img", { name: /Workforce overview over the selected period/ })).toBeVisible();
  await page.getByText("Show exact values").click();
  const rows = page.getByRole("table", { name: /Workforce timeline/ }).locator("tbody tr");
  await expect(rows).toHaveCount(12);
  await page.waitForTimeout(1200);
  await expect(rows).toHaveCount(12);
});

test("dashboard language preserves period values and exposes translated chart descriptions", async ({ page }, testInfo) => {
  await page.goto("/dashboard");
  await page.locator(".language-select select").selectOption("hu");
  await expect(page.locator("#timeline-title")).toHaveText("Munkaerő-idővonal");
  const timeline = page.locator(".dashboard-timeline");
  await timeline.locator("select").first().selectOption("week");
  await timeline.locator("summary").click();
  await expect(timeline.locator("tbody tr")).toHaveCount(7);
  const values = await timeline.locator("tbody").textContent();
  await page.locator(".language-select select").selectOption("ar");
  await expect(timeline.locator("select").first()).toHaveValue("week");
  await expect(timeline.locator("tbody")).toHaveText(values!);
  await expect(timeline.getByRole("img")).not.toHaveAttribute("aria-label", /over the selected period/);
  const firstDate = await timeline.locator(".timeline-ends span").first().boundingBox();
  const lastDate = await timeline.locator(".timeline-ends span").last().boundingBox();
  expect(firstDate!.x).toBeLessThan(lastDate!.x);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  if (process.env.CAPTURE_UI) await page.screenshot({ path: testInfo.outputPath("dashboard-arabic-mobile.png"), fullPage: true });
});
